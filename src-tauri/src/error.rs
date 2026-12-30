//! 画面に返すエラー。

use serde::ser::SerializeStruct;
use serde::{Serialize, Serializer};

/// コマンドの失敗。画面には `{ code, message }` の形で届く。
#[derive(Debug, thiserror::Error)]
pub enum AppError {
    /// 入力が条件を満たさない。
    #[error("{0}")]
    InvalidInput(String),
    /// sidecar を起動できない、または通信できない。
    #[error("Python の処理を起動できませんでした")]
    SidecarUnavailable(#[from] tauri_plugin_shell::Error),
    /// sidecar が制限時間内に終わらない。
    #[error("Python の処理が制限時間を超えました")]
    SidecarTimeout,
    /// sidecar が異常終了した、または応答を読めない。
    #[error("Python の処理が失敗しました")]
    SidecarFailed,
    /// sidecar がエラー応答を返した。
    #[error("Python の処理がエラーを返しました（{code}）: {message}")]
    SidecarRejected {
        /// sidecar 側のエラーコード。
        code: String,
        /// sidecar 側の説明。
        message: String,
    },
}

impl AppError {
    /// 画面側で分岐に使う識別子。
    #[must_use]
    pub const fn code(&self) -> &'static str {
        match self {
            Self::InvalidInput(_) => "invalid_input",
            Self::SidecarUnavailable(_) => "sidecar_unavailable",
            Self::SidecarTimeout => "sidecar_timeout",
            Self::SidecarFailed => "sidecar_failed",
            Self::SidecarRejected { .. } => "sidecar_rejected",
        }
    }
}

impl Serialize for AppError {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let mut state = serializer.serialize_struct("AppError", 2)?;
        state.serialize_field("code", self.code())?;
        state.serialize_field("message", &self.to_string())?;
        state.end()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn serializes_as_code_and_message() {
        let error = AppError::InvalidInput("入力が空です".to_owned());
        assert_eq!(
            serde_json::to_value(error).unwrap(),
            serde_json::json!({ "code": "invalid_input", "message": "入力が空です" })
        );
    }
}
