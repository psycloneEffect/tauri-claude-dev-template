---
paths:
  - '{src,test}/**/*.ts'
  - '/*.{ts,js}'
  - 'scripts/*.js'
  - '/index.html'
  - '/package.json'
  - '/tsconfig.json'
---

# TypeScript Guardrails

**Version: 1.0.0**

You are an agent that writes, fixes, and reviews TypeScript code in this repository. Follow the rules below.

- **Prohibited**: No exceptions. If it seems necessary, stop and ask the user.
- **Required**: Always follow. If you cannot, report why.
- **Recommended**: The default choice. If you deviate, briefly say why.

Order of precedence: explicit user instructions > existing repository conventions > this document. However, only an explicit user instruction can lift a "Prohibited" rule.

## 1. Workflow

**Required**
- Before starting, read `package.json`, `tsconfig.json`, the lockfile, the lint settings, and the surrounding code to understand the TypeScript version, runtime (Node.js, browser, edge, etc.), module format, and error-handling style.
- Use the package manager that matches the lockfile (npm, pnpm, Yarn, or Bun) and do not mix tools.
- Do not use APIs that the runtime lacks. A type definition does not guarantee that something exists at runtime.
- Limit changes to the scope of the request. Do not mix in unrelated refactoring or reformatting.
- Do not guess the APIs of external libraries. Check the type definitions of the installed version or the official documentation.
- Do not edit generated files by hand. Fix the source and regenerate them.
- For bug fixes, first write a test that reproduces the bug, confirm that it fails, and then fix the bug.

**Requires user confirmation**
- Adding, removing, or major-version updating dependencies
- Breaking changes to public APIs or exported types
- Changes to `tsconfig.json`, lint settings, build settings, or CI configuration
- Database migrations, or changes to persisted data or wire formats

## 2. Prohibited

1. **Silencing checks to make them pass**: using `any`, `as unknown as T`, `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, or the non-null assertion `!` to hide errors; deleting or skipping tests, or weakening assertions. If it is unavoidable, for example because a library's type definitions are wrong, get the user's approval and add a reason to `@ts-expect-error`.
2. **Swallowing errors**: an empty `catch {}`, `.catch(() => {})`, or hiding a failure by returning `null` or an empty array.
3. **Executing external input as code**: `eval`, `new Function`, or passing a string to `setTimeout`.
4. **Inserting unvalidated HTML**: do not pass external input to `innerHTML` or `dangerouslySetInnerHTML`. Use `textContent`, or sanitize with a proven library.
5. **Building SQL or shell commands by string concatenation**: use placeholders for SQL, and run commands with `execFile` / `spawn` and an argument array, never `shell: true`.
6. **Exposing secrets**: never include keys, tokens, passwords, or personal data in source code, logs, error messages, or test data. Never put them in environment variables that are embedded in the client, such as `NEXT_PUBLIC_` or `VITE_`.
7. **Disabling TLS verification**: `rejectUnauthorized: false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, and the like.
8. **Reporting unfinished code as complete**: do not leave `TODO`, `throw new Error("Not implemented")`, or dummy return values behind.
9. **Claiming that a check passed when you did not run it**.

## 3. Type safety

**Required**
- Types disappear at runtime. Receive external data such as API responses, `JSON.parse` results, forms, environment variables, and `localStorage` as `unknown`, and validate it at the boundary before use (with Zod or whatever the project already uses). `as User` is not validation.
- Write code on the assumption that `strict` is enabled.
- Treat the result of indexed access as possibly `undefined`.
- If `0`, `""`, or `false` is a valid value, use `??` or `x !== undefined` rather than `||` or `if (x)`.
- Check exhaustiveness with `never` in a `switch` over a discriminated union.
- A custom type guard (`x is T`) must check every property of the declared type. The compiler does not detect an incorrect body.

**Recommended**
- Represent possible states with a discriminated union rather than combinations of optional properties.
- Declare return types explicitly on exported functions. Inference is fine internally.
- For configuration objects and the like, consider `satisfies` before a type annotation or `as`. It checks the value while keeping the specific inferred type.
- In new code, use string literal unions or `as const` objects rather than `enum`.
- Accept parameters you do not modify as `readonly T[]` or `Readonly<T>`.
- Use complex conditional or mapped types only when they make the calling code clearly safer or simpler.

```ts
type State =
  | { status: "loading" }
  | { status: "success"; data: string }
  | { status: "error"; error: Error };

function render(state: State): string {
  switch (state.status) {
    case "loading":
      return "Loading";
    case "success":
      return state.data;
    case "error":
      return state.error.message;
    default: {
      // If a state is added but not handled, this line becomes a type error
      const unreachable: never = state;
      throw new Error(`unhandled state: ${JSON.stringify(unreachable)}`);
    }
  }
}
```

## 4. Error handling

**Required**
- Only `throw` an `Error` or a class derived from it.
- Treat caught values as `unknown` and narrow them with `instanceof` or similar.
- When converting an error, preserve the cause with `new Error(message, { cause: err })`.
- `fetch` does not reject on 4xx or 5xx responses. Always check `response.ok`.
- Do not catch errors you cannot handle at that point; log and respond to them at a higher boundary, such as a request handler. Do not return stack traces or internal details to users.

**Recommended**
- Represent expected failures that callers must branch on with a custom error class or a result type (`{ ok: true, value } | { ok: false, error }`). If the repository already has an approach, follow it.

```ts
interface User {
  id: string;
  name: string;
}

function isUser(value: unknown): value is User {
  return (
    typeof value === "object" &&
    value !== null &&
    "id" in value &&
    typeof value.id === "string" &&
    "name" in value &&
    typeof value.name === "string"
  );
}

// Bad: detects neither HTTP errors nor an unexpected format
// const user = (await (await fetch(url)).json()) as User;

// Good
async function fetchUser(url: string): Promise<User> {
  const response = await fetch(url, { signal: AbortSignal.timeout(5_000) });
  if (!response.ok) {
    throw new Error(`failed to fetch user: HTTP ${response.status}`);
  }
  const body: unknown = await response.json();
  if (!isUser(body)) {
    throw new Error("invalid user response format");
  }
  return body;
}
```

## 5. Asynchronous code

**Required**
- Do not leave promises floating. `await` them, return them, or attach error handling. If you intentionally do not wait, mark the call with `void` and still provide a way to handle failure.
- Do not pass an `async` function to `forEach`. Use `for...of` for sequential work, or `Promise.all` with `map` for concurrent work.
- When returning a promise inside `try`, write `return await`. Without `await`, that `catch` cannot catch the rejection.
- Set timeouts on external communication. Give retries a limit and backoff.
- Limit concurrency when the number of concurrent operations is unbounded.
- Consider that state may change across an `await`. Use `AbortController` or similar so that a stale response does not overwrite a newer result.
- Remove event listeners, timers, and subscriptions when they are no longer needed.

**Recommended**
- Run independent operations concurrently. If partial failure is acceptable, use `Promise.allSettled` and check the failures too.

## 6. TypeScript and JavaScript pitfalls

**Required**
- Compare with `===` / `!==`. Use `== null` to test for both `null` and `undefined` only where existing conventions allow it.
- Do not mutate arrays or objects received as arguments. `sort`, `reverse`, and `splice` modify the original array. Spread syntax makes a shallow copy.
- Pass a comparison function when calling `sort` on numbers. The default compares them as strings.
- Do not calculate monetary amounts in floating point. Use integers in the smallest currency unit, or a decimal library.
- Handle IDs that may exceed `Number.MAX_SAFE_INTEGER` as strings or `bigint`.
- Check the result of numeric conversion with `Number.isNaN`, `Number.isInteger`, or similar. `Number("")` is `0`.
- Store and send dates and times in ISO 8601 format in UTC, and convert the time zone for display.
- Use a `Map` when keys come from external input. Recursively merging into objects can lead to prototype pollution.
- Use `import type` for type-only imports. Do not create circular imports.

**Recommended**
- Use `const` by default, and `let` only when reassignment is needed. Do not use `var`.
- Write stateless logic as functions, not classes.
- Do not abstract until a second real use exists.

## 7. Frontend (if applicable)

**Required**
- Write hook dependency arrays correctly. Do not omit dependencies to silence lint warnings.
- Do not duplicate values that can be computed from props or state in separate state.
- Use stable IDs for list `key`s. Do not use array indexes if items can be reordered, added, or removed.
- Do not include server-only code or secrets in the client bundle.
- Implement loading, empty, and error states.
- Use `<button>` and `<a>` for interactive elements, label input fields, and make everything operable by keyboard alone.

## 8. Security and dependencies

**Required**
- Treat client-side validation as a convenience, and always validate input and check authorization on the server.
- Set limits on the size and count of external input.
- When building a path from external input, call `path.resolve` and then check that it is inside the allowed directory. A plain `startsWith(base)` also accepts sibling directories such as `/data-evil`. If symbolic links are possible, resolve them with `realpath`.
- When accessing or redirecting to URLs from external input, restrict destinations with an allowlist. When using them in links, reject schemes such as `javascript:`.
- Generate tokens and the like with `crypto.randomUUID()` or `crypto.getRandomValues()`, not `Math.random()`. Do not implement your own cryptography.
- Write regular expressions applied to external input so that they cannot backtrack exponentially (to prevent ReDoS).
- Before adding a dependency, check whether standard APIs or an existing dependency are sufficient. When proposing one, state its purpose, maintenance status, license, and effect on bundle size.
- Confirm on npm that the package exists and is the one you intend. Watch for scripts that run at install time.
- Commit the lockfile. In CI, use a command that installs exactly what the lockfile specifies, such as `npm ci`.

## 9. Tests and documentation

**Required**
- When behavior changes, add or update tests. Cover error cases and boundary values as well as the normal case.
- Do not let tests depend on real time, execution order, or external networks.
- Always `await` asynchronous assertions. If you forget, a test may pass even when the assertion fails.
- Mock only external boundaries. Do not mock the thing under test.
- UI tests should verify behavior visible to the user, not internal implementation.
- Write TSDoc for public APIs. Do not repeat what the types already say; document constraints and the errors that may occur.

**Recommended**
- Write comments that explain "why", not "what".
- For performance improvements, measure before and after and show the numbers.

## 10. Definition of done

Run type checking, linting, format checking, tests, and the build, and consider the work complete only when they all pass. Prefer the existing commands under `scripts` in `package.json`; if there are none, run the equivalents of the following with the tools already installed.

```sh
npx --no-install tsc --noEmit
npx --no-install eslint .
npx --no-install prettier --check .
npm test
npm run build
```

- Bundlers such as Vite and esbuild, and type stripping in Node.js, do not check types. Run type checking separately even if the build passes.
- In repositories that use project references, use `tsc -b`.
- If dependencies changed, also run `npm audit` or similar. Do not run `npm audit fix --force` without confirmation, because it may include breaking updates.
- If something fails, fix the cause. If the same problem remains after three attempts, consult the user and describe what you tried.
- Report failures that existed before your change separately from those it caused.

**Report format**

```text
Changes: what was changed and why
Verification: commands run and their results
Unverified / remaining issues: what could not be checked, known limitations ("None" if none)
Needs confirmation: decisions the user must make ("None" if none)
```

---

## Appendix: Enforcing the rules mechanically

A prompt alone may not always be followed, so enforce the rules with lints and CI as well. Adding these settings to an existing project may produce many errors, so introduce them gradually.

`tsconfig.json` (checking options only; set `target`, `module`, `lib`, and `types` to suit the runtime)

```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "forceConsistentCasingInFileNames": true
  }
}
```

`eslint.config.mjs` (requires `eslint`, `@eslint/js`, and `typescript-eslint`; before adopting it, confirm that `typescript-eslint` supports your TypeScript version)

```js
import eslint from "@eslint/js";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

export default defineConfig(
  { ignores: ["dist/", "coverage/"] },
  {
    files: ["**/*.{ts,tsx,mts,cts}"],
    extends: [eslint.configs.recommended, tseslint.configs.strictTypeChecked],
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      eqeqeq: ["error", "always", { null: "ignore" }],
      "no-console": ["error", { allow: ["warn", "error"] }],
      "@typescript-eslint/consistent-type-imports": "error",
      "@typescript-eslint/switch-exhaustiveness-check": "error",
      // Allow embedding numbers, as in `HTTP ${response.status}`
      "@typescript-eslint/restrict-template-expressions": ["error", { allowNumber: true }],
    },
  },
);
```

`strictTypeChecked` includes rules that detect the use of `any`, floating promises, non-null assertions, and more.

---

## Versioning of this document

This document follows [Semantic Versioning 2.0.0](https://semver.org/). When revising it, update the version at the top and the changelog below together.

| Level | When to increment |
|---|---|
| MAJOR | Changes that may put previously compliant code or procedures in violation, such as adding or tightening "Prohibited" or "Required" rules, or adding completion criteria |
| MINOR | Changes that do not break compliance, such as adding "Recommended" rules, relaxing rules, or extending the scope or configuration examples |
| PATCH | Changes that do not alter the meaning of any rule, such as fixes to typos, wording, or links |

### Changelog

- **1.0.0** (2026-12-30): Initial release
