//! 画面から `invoke` で呼ぶコマンド。入力の検証と、sidecar の呼び出しだけを書く。

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Runtime};

use crate::error::AppError;
use crate::sidecar;

const MAX_TEXT_BYTES: usize = 1024 * 1024;

/// テキストの集計結果。
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TextStats {
    /// 文字数（コードポイント数）。
    pub characters: u64,
    /// 空白区切りの単語数。
    pub words: u64,
    /// 行数。
    pub lines: u64,
}

#[derive(Debug, Serialize)]
struct AnalyzeTextPayload<'a> {
    text: &'a str,
}

/// テキストの文字数・単語数・行数を Python で数える。
///
/// # Errors
///
/// 入力が空白のみか 1 MiB を超える場合は [`AppError::InvalidInput`]、
/// sidecar の失敗はそれぞれに対応する [`AppError`] を返す。
#[tauri::command]
pub async fn analyze_text<R: Runtime>(
    app: AppHandle<R>,
    text: String,
) -> Result<TextStats, AppError> {
    validate_text(&text)?;
    sidecar::call(&app, "analyze_text", AnalyzeTextPayload { text: &text }).await
}

fn validate_text(text: &str) -> Result<(), AppError> {
    if text.trim().is_empty() {
        return Err(AppError::InvalidInput(
            "テキストを入力してください".to_owned(),
        ));
    }
    if text.len() > MAX_TEXT_BYTES {
        return Err(AppError::InvalidInput(
            "テキストが長すぎます（上限 1 MiB）".to_owned(),
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blank_text_is_invalid() {
        assert!(matches!(
            validate_text(" \n"),
            Err(AppError::InvalidInput(_))
        ));
    }

    #[test]
    fn text_over_limit_is_invalid() {
        assert!(validate_text(&"a".repeat(MAX_TEXT_BYTES)).is_ok());
        assert!(matches!(
            validate_text(&"a".repeat(MAX_TEXT_BYTES + 1)),
            Err(AppError::InvalidInput(_))
        ));
    }
}
