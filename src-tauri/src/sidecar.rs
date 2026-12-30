//! Python の sidecar との通信。
//!
//! 要求ごとにプロセスを起動し、JSON を 1 行渡して 1 行受け取る。
//! 形は `contracts/` の JSON で Python・TypeScript と揃える。

use std::time::Duration;

use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};
use tauri::async_runtime::Receiver;
use tauri::{AppHandle, Runtime};
use tauri_plugin_shell::ShellExt;
use tauri_plugin_shell::process::CommandEvent;

use crate::error::AppError;

const SIDECAR_NAME: &str = "python-sidecar";
const TIMEOUT: Duration = Duration::from_secs(30);

#[derive(Debug, Serialize)]
struct Request<'a, P> {
    command: &'a str,
    payload: P,
}

#[derive(Debug, Deserialize)]
#[serde(tag = "status", rename_all = "snake_case")]
enum Response<T> {
    Ok { data: T },
    Error { error: ErrorBody },
}

#[derive(Debug, Deserialize)]
struct ErrorBody {
    code: String,
    message: String,
}

/// sidecar のコマンドを 1 回実行する。
///
/// # Errors
///
/// 起動・通信の失敗、30 秒の制限時間超過、異常終了、エラー応答のときに [`AppError`] を返す。
pub async fn call<R, P, T>(app: &AppHandle<R>, command: &str, payload: P) -> Result<T, AppError>
where
    R: Runtime,
    P: Serialize,
    T: DeserializeOwned,
{
    let request = encode_request(command, payload)?;
    let (events, mut child) = app.shell().sidecar(SIDECAR_NAME)?.spawn()?;
    child.write(&request)?;

    let Ok(stdout) = tokio::time::timeout(TIMEOUT, collect_stdout(events)).await else {
        child.kill()?;
        return Err(AppError::SidecarTimeout);
    };
    decode_response(&stdout?)
}

fn encode_request<P: Serialize>(command: &str, payload: P) -> Result<Vec<u8>, AppError> {
    let mut line = serde_json::to_vec(&Request { command, payload }).map_err(|err| {
        eprintln!("[sidecar] failed to encode request: {err}");
        AppError::SidecarFailed
    })?;
    line.push(b'\n');
    Ok(line)
}

fn decode_response<T: DeserializeOwned>(stdout: &[u8]) -> Result<T, AppError> {
    match serde_json::from_slice(stdout) {
        Ok(Response::Ok { data }) => Ok(data),
        Ok(Response::Error { error }) => Err(AppError::SidecarRejected {
            code: error.code,
            message: error.message,
        }),
        Err(err) => {
            eprintln!("[sidecar] failed to decode response: {err}");
            Err(AppError::SidecarFailed)
        }
    }
}

/// 終了まで待って標準出力を集める。標準エラー（Python の traceback など）はログに流す。
async fn collect_stdout(mut events: Receiver<CommandEvent>) -> Result<Vec<u8>, AppError> {
    let mut stdout = Vec::new();
    while let Some(event) = events.recv().await {
        match event {
            CommandEvent::Stdout(bytes) => stdout.extend(bytes),
            CommandEvent::Stderr(bytes) => {
                eprintln!("[sidecar] {}", String::from_utf8_lossy(&bytes).trim_end());
            }
            CommandEvent::Error(err) => eprintln!("[sidecar] {err}"),
            CommandEvent::Terminated(status) if status.code == Some(0) => return Ok(stdout),
            CommandEvent::Terminated(status) => {
                eprintln!("[sidecar] exited abnormally: {status:?}");
                return Err(AppError::SidecarFailed);
            }
            _ => {}
        }
    }
    Err(AppError::SidecarFailed)
}

#[cfg(test)]
mod tests {
    use serde_json::{Value, json};

    use super::*;

    fn contract(source: &str) -> Value {
        serde_json::from_str(source).unwrap()
    }

    #[test]
    fn request_matches_contract() {
        let contract = contract(include_str!("../../contracts/analyze-text.json"));
        let line = encode_request("analyze_text", &contract["request"]["payload"]).unwrap();

        // 要求は 1 行で渡す約束なので、途中に改行があってはいけない
        assert_eq!(line.iter().position(|b| *b == b'\n'), Some(line.len() - 1));
        assert_eq!(
            serde_json::from_slice::<Value>(&line).unwrap(),
            contract["request"]
        );
    }

    #[test]
    fn error_response_becomes_rejected() {
        let contract = contract(include_str!("../../contracts/error.json"));
        let result = decode_response::<Value>(contract["response"].to_string().as_bytes());
        assert!(matches!(
            result,
            Err(AppError::SidecarRejected { code, .. }) if code == "unknown_command"
        ));
    }

    #[test]
    fn broken_response_becomes_failed() {
        for broken in ["", "not json", &json!({ "status": "ok" }).to_string()] {
            let result = decode_response::<Value>(broken.as_bytes());
            assert!(matches!(result, Err(AppError::SidecarFailed)), "{broken}");
        }
    }
}
