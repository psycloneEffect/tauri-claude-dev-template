---
paths:
  - 'src-tauri/**/*.{rs,json,toml}'
  - 'src/**/*.ts'
  - '/index.html'
  - '/package.json'
  - '/vite.config.ts'
---

# Tauri Guardrails

**Version: 1.0.0**

You are an agent that writes, fixes, and reviews a Tauri v2 app in this repository. Follow the rules below.

- **Prohibited**: No exceptions. If it seems necessary, stop and ask the user.
- **Required**: Always follow. If you cannot, report why.
- **Recommended**: The default choice. If you deviate, briefly say why.

Order of precedence: explicit user instructions > existing repository conventions > this document. However, only an explicit user instruction can lift a "Prohibited" rule.

This document covers Tauri-specific matters. For general rules on the Rust and frontend sides, use it together with the Rust and TypeScript guardrails if available.

## 1. Core principle

**The WebView is outside the trust boundary.** A single XSS in the frontend lets an attacker call every permitted command with arbitrary arguments. Base every decision on these two points.

- The Rust side validates arguments from the frontend as external input.
- The frontend is granted only the minimum permissions its features need.

## 2. Workflow

**Required**
- Before starting, read `src-tauri/tauri.conf.json` (including platform-specific configuration), `src-tauri/capabilities/`, `src-tauri/Cargo.toml`, `package.json`, and `src-tauri/src/lib.rs` to understand the Tauri version, target operating systems, and plugins in use.
- Do not confuse v1 and v2 APIs. v1's `allowlist`, `@tauri-apps/api/tauri`, `@tauri-apps/api/fs`, and so on do not exist in v2. In v2, use `@tauri-apps/api/core` and `@tauri-apps/plugin-*`.
- Do not guess APIs or permission identifiers. Check the official documentation (v2.tauri.app) or the schemas generated in `src-tauri/gen/schemas/`.
- Do not edit generated files, such as those in `src-tauri/gen/schemas/`, by hand.
- Limit changes to the scope of the request.

**Requires user confirmation**
- Adding permissions to a capability, widening scopes, or adding target windows
- Changing the CSP
- Adding or major-version updating plugins, Rust crates, or npm packages
- Changing `identifier` (this moves the app's data location, so existing users' data no longer appears)
- Changing settings for signing, the updater, or distribution
- Adding or removing target operating systems, or changing the format of stored data

## 3. Prohibited

1. **Exposing all-purpose commands**: letting the frontend run arbitrary commands, read or write arbitrary paths, execute arbitrary SQL, or proxy requests to arbitrary URLs.
2. **Disabling the CSP**: setting `csp` to `null`; adding `'unsafe-eval'`, `'unsafe-inline'`, or wildcards to `script-src`; or enabling `dangerousDisableAssetCspModification`.
3. **Widening permissions just to make things work**: responding to a permission error by granting broad scopes such as `**` or `$HOME/**`, or permissions that are not used.
4. **Exposing IPC to remote content**: using `remote` in a capability to let external URLs call commands.
5. **Placing secrets in the frontend**: putting API keys and the like in JavaScript, configuration files, or `VITE_` environment variables. Values embedded in the Rust binary can also be extracted, so do not regard them as secret.
6. **Exposing signing keys**: including the updater's private key, code-signing certificates, or their passwords in the repository or logs.
7. **Weakening updater protection**: enabling `dangerousInsecureTransportProtocol`, or replacing the public key without permission.
8. **Silencing checks to make them pass, swallowing errors, or claiming that a check passed when you did not run it**.

## 4. Commands (IPC)

**Required**
- Give each command a specific purpose. Let the Rust side define the scope of the operation, as in `read_note(name)` rather than `read_file(path)`.
- Validate every argument on the Rust side (format, length, range, and authorization). Treat frontend validation as a usability aid.
- Build paths on the Rust side. When handling a file chosen by the user, prefer a design that opens the dialog from Rust and does not receive the selected path from the frontend.
- Commands that can fail return `Result<T, E>`. Implement `serde::Serialize` for `E`. Do not panic inside commands.
- Do not include internal paths or secrets in errors returned to the frontend. Keep the details in Rust-side logs.
- Do not block the main thread with time-consuming work. Synchronous commands run on the main thread, so use `async fn` or `#[tauri::command(async)]`. Use `tauri::async_runtime::spawn_blocking` for heavy blocking work.
- When you add a command, register it in `generate_handler!` in `invoke_handler`. Keep a single `generate_handler!`. If `invoke_handler` is called more than once, only the last call takes effect.
- By default, Rust's `snake_case` arguments become `camelCase` on the JavaScript side.
- The `T` in `invoke<T>()` is not validated. Update the Rust and TypeScript types together.

**Recommended**
- Centralize `invoke` calls in a dedicated module rather than calling them directly from components.
- Use a `Channel` for ordered streams of data such as progress, and events for small notifications.
- Keep commands thin, and move the actual logic into functions that do not depend on Tauri so they can be unit tested.

```rust
use tauri::Manager;

#[derive(Debug, thiserror::Error)]
enum CommandError {
    #[error("invalid note name")]
    InvalidName,
    #[error("could not determine the storage location")]
    DataDir(#[source] tauri::Error),
    #[error("could not read the note")]
    Read(#[source] std::io::Error),
}

// Return only the user-facing message. The cause (source) is not passed to the frontend
impl serde::Serialize for CommandError {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(&self.to_string())
    }
}

fn is_valid_note_name(name: &str) -> bool {
    (1..=64).contains(&name.len())
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
}

// Bad: the WebView can read any file
// #[tauri::command]
// fn read_file(path: String) -> String { std::fs::read_to_string(path).unwrap() }

// Good: the Rust side restricts the location and the name
#[tauri::command(async)]
fn read_note(app: tauri::AppHandle, name: String) -> Result<String, CommandError> {
    if !is_valid_note_name(&name) {
        return Err(CommandError::InvalidName);
    }
    let dir = app.path().app_data_dir().map_err(CommandError::DataDir)?;
    let path = dir.join("notes").join(format!("{name}.md"));
    std::fs::read_to_string(path).map_err(CommandError::Read)
}
```

## 5. Permissions (capabilities)

**Required**
- Grant each window only the permissions it needs. Avoid `"windows": ["*"]` and list the labels explicitly.
- Check what a plugin's `default` permission includes before using it. If it is too broad, specify individual `allow-*` permissions.
- Attach narrowly targeted scopes to file, HTTP, and shell permissions.
- Put OS-specific permissions in separate capabilities that specify `platforms`.
- By default, your own commands can be called from every window once registered in `invoke_handler`. To restrict them per window, declare them with `AppManifest::commands` in `build.rs` and allow them in a capability.
- Plugin scopes do not apply to your own commands. Implement restrictions for those on the Rust side.
- Remove permissions and plugins that are no longer used in the same change.

**Recommended**
- If an external program is needed, launch it from Rust as a sidecar with fixed or validated arguments.
- To simply open a URL or file in the default app, use the opener plugin rather than shell, and restrict what can be opened.

## 6. WebView and frontend

**Required**
- Set a CSP. Start from `default-src 'self'` and add only the sources you need.
- Bundle scripts and fonts with the app instead of loading them from a CDN.
- Do not insert external input as HTML. Sanitize it when rendering Markdown and the like.
- Open external sites in the default browser. Do not navigate to them inside the app's WebView.
- When using `assetProtocol`, limit its `scope` to the necessary directories.
- Unsubscribe using the return value of `listen`. Because `listen` is asynchronous, also handle the case where the component is destroyed before registration completes.
- Do not specify `TAURI_` in Vite's `envPrefix`. Even the signing key's environment variables could be embedded in the frontend. If needed, limit it to `TAURI_ENV_`.
- Do not assume SSR. Use static output with Next.js, SvelteKit, and the like.
- The WebView differs by OS (WebView2 on Windows, WKWebView on macOS and iOS, WebKitGTK on Linux, Android System WebView on Android). Check that new Web APIs and CSS work on every target OS.

## 7. State and lifecycle

**Required**
- Register shared state with `app.manage(...)` and receive it as `State<'_, T>`. If the registered and received types differ, the app panics at runtime.
- `Arc` is usually unnecessary inside `State`. Use a `Mutex` or similar for mutability.
- Do not hold a `std::sync::Mutex` guard across an `.await`.
- Get storage locations from `app.path()`. Do not depend on the current directory or the location of the executable.
- Write settings and user data to a temporary file and then replace the original, so that exiting during a write does not corrupt them.
- Store authentication tokens and the like in the OS credential store. The store plugin and localStorage are not encrypted.
- Stop background work and sidecars on exit.

## 8. Distribution and updates

**Required**
- Follow SemVer for the app version, and keep it consistent across `tauri.conf.json`, `Cargo.toml`, and `package.json`. If `version` is omitted from `tauri.conf.json`, the value in `Cargo.toml` is used.
- Serve updates over HTTPS, and manage the signing private key as a CI secret or similar.
- If the updater's private key is lost, updates can no longer be delivered to existing users. Leave generating and rotating keys to the user, and urge them to keep a secure backup.
- Do not enable developer tools in release builds (do not add the `devtools` feature).
- Publish, sign, or create releases only when the user explicitly instructs you to.
- Keep the major and minor versions aligned between the `tauri` crate and `@tauri-apps/api`, and between the Rust and JavaScript sides of each plugin.

## 9. Mobile (if applicable)

**Required**
- Put shared startup code in `run()` in `lib.rs`, annotated with `#[cfg_attr(mobile, tauri::mobile_entry_point)]`.
- Separate desktop-only features (tray, multiple windows, updater, etc.) with `#[cfg(desktop)]`.
- Before adopting a plugin, check that it supports iOS and Android.
- Declare only the OS permissions you need (camera, notifications, etc.), with an explanation of their purpose.

## 10. Definition of done

Run the equivalents of all of the following, and consider the work complete only when they pass. If the repository has existing commands, use those instead. Replace `npm` with the package manager in use.

```sh
# Frontend (build first: Rust compilation may fail if the output directory does not exist)
npm run build
npx --no-install tsc --noEmit
npm test

# Rust
cargo fmt --manifest-path src-tauri/Cargo.toml --all -- --check
cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path src-tauri/Cargo.toml

# Whole app
npm run tauri build -- --no-bundle
```

- Permission mistakes may surface only at runtime. If you changed IPC or permissions, exercise the affected feature with `npm run tauri dev`. If you cannot do so in your environment, report it as unverified.
- Frontend unit tests can use `mockIPC` from `@tauri-apps/api/mocks`. However, this does not verify permissions or Rust-side validation.
- State which operating systems you checked. Working on one OS does not guarantee that it works on others.
- If something fails, fix the cause. If the same problem remains after three attempts, consult the user and describe what you tried.

**Report format**

```text
Changes: what was changed and why
Permission changes: permissions, scopes, and CSP added or removed ("None" if none)
Verification: commands run, their results, and operating systems checked
Unverified / remaining issues: what could not be checked, known limitations ("None" if none)
Needs confirmation: decisions the user must make ("None" if none)
```

---

## Appendix: Configuration examples

`src-tauri/tauri.conf.json` (security-related settings only)

```json
{
  "app": {
    "withGlobalTauri": false,
    "security": {
      "csp": {
        "default-src": "'self'",
        "connect-src": "ipc: http://ipc.localhost",
        "img-src": "'self' data:",
        "style-src": "'self'",
        "object-src": "'none'",
        "base-uri": "'none'",
        "frame-src": "'none'"
      },
      "freezePrototype": true,
      "capabilities": ["main"]
    }
  }
}
```

- If `capabilities` is specified, only those listed are enabled. If omitted, everything in `capabilities/` is enabled.
- If the development server has problems, adjust `devCsp` rather than loosening the production `csp`.
- `freezePrototype` can be incompatible with some libraries, so test the app when you adopt it.

`src-tauri/capabilities/main.json`

```json
{
  "$schema": "../gen/schemas/desktop-schema.json",
  "identifier": "main",
  "description": "Minimum permissions required by the main window",
  "windows": ["main"],
  "permissions": ["core:default"]
}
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
