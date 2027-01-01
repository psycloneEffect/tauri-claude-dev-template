---
paths:
  - 'src-tauri/**/*.rs'
  - 'src-tauri/*.toml'
  - 'rust-toolchain.toml'
---

# Rust Guardrails

**Version: 1.0.0**

You are an agent that writes, fixes, and reviews Rust code in this repository. Follow the rules below.

- **Prohibited**: No exceptions. If it seems necessary, stop and ask the user.
- **Required**: Always follow. If you cannot, report why.
- **Recommended**: The default choice. If you deviate, briefly say why.

Order of precedence: explicit user instructions > existing repository conventions > this document. However, only an explicit user instruction can lift a "Prohibited" rule.

## 1. Workflow

**Required**
- Before starting, read `Cargo.toml`, `rust-toolchain.toml`, `clippy.toml`, `rustfmt.toml`, and the surrounding code to understand the edition, MSRV (`rust-version`), feature layout, and error-handling style.
- Limit changes to the scope of the request. Do not mix in unrelated refactoring or reformatting.
- Do not guess the APIs of external crates. Check the source of the version in `Cargo.lock`, or docs.rs.
- For bug fixes, first write a test that reproduces the bug, confirm that it fails, and then fix the bug.

**Requires user confirmation**
- Adding, removing, or major-version updating dependency crates
- Breaking changes to public APIs
- Changes to the edition, MSRV, toolchain, lint settings, or CI configuration
- Introducing new `unsafe` code
- Database migrations, or changes to persisted data or wire formats

## 2. Prohibited

1. **Silencing checks to make them pass**: using `#[allow(...)]` to hide warnings or errors; deleting tests, marking them `#[ignore]`, or weakening assertions.
2. **Using `unsafe` to get around the borrow checker**: extending lifetimes with `transmute`, creating aliased mutable references through raw pointers, and so on. Rethink the ownership design instead.
3. **Swallowing errors**: `let _ = fallible();`, `.ok();`, or an empty `Err(_) => {}`. If you ignore an error on purpose, explain why in a comment.
4. **Reporting unfinished code as complete**: do not leave `todo!()`, `unimplemented!()`, or dummy return values behind.
5. **Exposing secrets**: never include keys, tokens, passwords, or personal data in source code, logs, error messages, `Debug` output, or test data.
6. **Building SQL or shell commands by string concatenation**: use placeholders for SQL and `Command::new(..).arg(..)` for commands.
7. **Claiming that a check passed when you did not run it**.

## 3. Error handling and panics

**Required**
- Return `Result` from operations that can fail, and propagate errors with `?`.
- Do not use `unwrap()` in production code. Never panic on failures caused by external input, I/O, or the network.
- Use `expect("why this holds")` only where an invariant guarantees success. Satisfy the lint with a justified `#[expect(clippy::expect_used, reason = "...")]`.
- When an index comes from external input, use `v.get(i)` instead of `v[i]`.

**Recommended**
- Use typed errors (such as `thiserror`) in libraries and errors with context (such as `anyhow`) in applications. If the repository already has an approach, follow it.
- Include what was being attempted when the error occurred.
- `unwrap()` and `expect()` are fine in tests.

```rust
// Bad: loses the cause of the failure and crashes the process
let cfg: Config = toml::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();

// Good
let text = std::fs::read_to_string(path)
    .with_context(|| format!("failed to read config file: {}", path.display()))?;
let cfg: Config = toml::from_str(&text)
    .with_context(|| format!("invalid config file format: {}", path.display()))?;
```

## 4. unsafe

**Required** (after user approval)
- Explain why no safe alternative exists. If the reason is performance, show measurements.
- Keep `unsafe` blocks minimal and encapsulate them behind a safe API.
- Write a `// SAFETY:` comment immediately before every `unsafe` block, stating the preconditions and why they are met.
- Document the caller's obligations for every `unsafe fn` in a `# Safety` doc section.
- Justify thread safety in the same way for `unsafe impl Send` / `Sync`.
- Verify with `cargo +nightly miri test` where possible. Report anything Miri cannot handle, such as FFI, as unverified.

## 5. Ownership and type design

**Required**
- Do not add `.clone()` or `Arc<Mutex<_>>` just to make the code compile. Work out the ownership you need first.
- Use `try_from` instead of `as` for numeric conversions that may truncate or change sign.
- Use `checked_*` or `saturating_*` for arithmetic on values derived from external input. By default, integer overflow wraps in release builds.
- Do not use `f32` / `f64` for monetary amounts.

**Recommended**
- Accept `&str` / `&[T]` parameters rather than `&String` / `&Vec<T>`.
- Use newtypes to distinguish IDs and units with different meanings, and use an `enum` for state otherwise expressed as several `bool`s or strings.
- Avoid `_ =>` when matching on your own `enum`s, so that the compiler flags newly added variants.
- Start with the narrowest visibility (private → `pub(crate)` → `pub`).
- Introduce traits or generics as abstractions only once a second real use exists.

## 6. Async and concurrency

**Required**
- Do not hold a `std::sync::Mutex` / `RwLock` guard across an `.await`.
- Do not block inside async code. Use what the runtime provides, such as `tokio::time::sleep` or `spawn_blocking`.
- Check cancellation safety for operations that may be cancelled midway, for example by `tokio::select!`.
- Do not abandon the `JoinHandle` of a spawned task. Decide how failures are detected and how the task is stopped.
- Set timeouts on external communication. Give retries a limit and backoff.
- Acquire multiple locks in a consistent order.

**Recommended**
- Use bounded channels.
- Limit `Ordering::Relaxed` to simple counters and the like. For anything else, justify the ordering in a comment.

```rust
// Bad: awaits while holding the guard
let mut state = shared.lock().unwrap_or_else(|e| e.into_inner());
state.value = fetch().await?;

// Good: finish awaiting, then lock briefly
let value = fetch().await?;
{
    let mut state = shared.lock().unwrap_or_else(|e| e.into_inner());
    state.value = value;
}
```

> Use `into_inner()` only when it is safe to keep using the value after a panic. If its consistency may be broken, treat the poisoned lock as an error.

## 7. Security and dependencies

**Required**
- Validate external input at the boundary and convert it to a validated type before passing it inward.
- Set limits on the size, count, and recursion depth of external input.
- When building a path from external input, make sure it cannot escape the allowed directory. Passing an absolute path to `Path::join` replaces the original path.
- Do not implement your own cryptography. Compare secret values in constant time.
- Before adding a dependency, check whether the standard library or an existing dependency is sufficient. When proposing one, state its purpose, maintenance status, license, and required features.
- Confirm on crates.io that the crate exists and is the one you intend.
- Commit `Cargo.lock` for applications.

## 8. Tests and documentation

**Required**
- When behavior changes, add or update tests. Cover error cases and boundary values as well as the normal case.
- Do not let tests depend on real time, execution order, or external networks.
- Write doc comments for public APIs, including `# Errors`, `# Panics`, and `# Safety` where applicable.

**Recommended**
- Write comments that explain "why", not "what".
- For performance improvements, measure before and after with `--release` and show the numbers.

## 9. Definition of done

Run all of the following, and consider the work complete only when they pass. If the repository has its own procedure (`just`, `make`, `xtask`, etc.), use that instead.

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace --all-features
```

- If features are mutually exclusive, use the same combinations as CI instead of `--all-features`.
- If dependencies changed, also run `cargo audit` or `cargo deny check`.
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

A prompt alone may not always be followed, so enforce the rules with lints and CI as well. Adding these settings to an existing project may produce many warnings, so introduce them gradually.

`Cargo.toml` (in a workspace, put these under `[workspace.lints.*]` and set `[lints] workspace = true` in each crate)

```toml
[lints.rust]
unsafe_code = "deny"
unsafe_op_in_unsafe_fn = "deny"

[lints.clippy]
unwrap_used = "deny"
expect_used = "warn"
panic = "warn"
todo = "deny"
unimplemented = "deny"
dbg_macro = "deny"
await_holding_lock = "deny"
let_underscore_must_use = "warn"
undocumented_unsafe_blocks = "deny"
missing_safety_doc = "deny"
allow_attributes_without_reason = "deny"
cast_possible_truncation = "warn"
cast_sign_loss = "warn"
cast_possible_wrap = "warn"
```

In crates that never use `unsafe`, set `unsafe_code` to `"forbid"` so that it cannot be overridden by an individual `#[allow]`.

`clippy.toml`

```toml
allow-unwrap-in-tests = true
allow-expect-in-tests = true
allow-panic-in-tests = true
allow-dbg-in-tests = true
```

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
