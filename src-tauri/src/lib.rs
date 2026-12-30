//! Tauri アプリ本体。画面（TypeScript）と Python の sidecar をつなぐ。

pub mod commands;
pub mod error;
pub mod sidecar;

/// アプリを起動し、終了するまで待つ。
///
/// # Errors
///
/// Tauri の初期化に失敗した場合にエラーを返す。
pub fn run() -> tauri::Result<()> {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .invoke_handler(tauri::generate_handler![commands::analyze_text])
        .run(tauri::generate_context!())
}
