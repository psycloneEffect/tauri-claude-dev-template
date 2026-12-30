//! 実際の Python sidecar を起動する結合テスト。先に `npm run sidecar:build` が必要。

use std::env::{self, consts::EXE_SUFFIX};
use std::fs;
use std::sync::Once;

use serde_json::{Value, json};
use tauri::test::{MockRuntime, mock_builder, mock_context, noop_assets};
use tauri_app_lib::commands::{TextStats, analyze_text};
use tauri_app_lib::error::AppError;
use tauri_app_lib::sidecar;

/// tauri-build が target/debug/ に置いた sidecar を、テストの実行ファイルの隣に写す。
///
/// tauri-plugin-shell は実行ファイルの隣（`deps/` なら 1 つ上）だけを探すが、
/// Cargo 1.100 ではテストの実行ファイルがさらに深い場所に置かれるため。
fn place_sidecar() {
    static PLACED: Once = Once::new();
    PLACED.call_once(|| {
        let file_name = format!("python-sidecar{EXE_SUFFIX}");
        let test_exe = env::current_exe().unwrap();
        let source = test_exe
            .ancestors()
            .skip(2)
            .map(|dir| dir.join(&file_name))
            .find(|path| path.is_file())
            .expect("sidecar not found: run `npm run sidecar:build` first");
        fs::copy(source, test_exe.with_file_name(file_name)).unwrap();
    });
}

fn app() -> tauri::App<MockRuntime> {
    place_sidecar();
    mock_builder()
        .plugin(tauri_plugin_shell::init())
        .build(mock_context(noop_assets()))
        .expect("failed to build mock app")
}

#[tokio::test]
async fn analyze_text_returns_stats_from_python() {
    let contract: Value =
        serde_json::from_str(include_str!("../../contracts/analyze-text.json")).unwrap();
    let text = contract["request"]["payload"]["text"].as_str().unwrap();
    let expected: TextStats = serde_json::from_value(contract["response"]["data"].clone()).unwrap();

    let stats = analyze_text(app().handle().clone(), text.to_owned()).await;

    assert_eq!(stats.unwrap(), expected);
}

#[tokio::test]
async fn unknown_command_is_rejected_by_python() {
    let result = sidecar::call::<_, _, Value>(app().handle(), "no_such_command", json!({})).await;
    assert!(matches!(
        result,
        Err(AppError::SidecarRejected { code, .. }) if code == "unknown_command"
    ));
}
