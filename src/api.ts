import { invoke } from '@tauri-apps/api/core';

/** Python が返す集計結果。形は contracts/analyze-text.json で Rust・Python と揃える。 */
export interface TextStats {
  characters: number;
  words: number;
  lines: number;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

export function isTextStats(value: unknown): value is TextStats {
  return (
    isRecord(value) &&
    typeof value.characters === 'number' &&
    typeof value.words === 'number' &&
    typeof value.lines === 'number'
  );
}

/**
 * テキストを集計する。
 *
 * @param text - 集計するテキスト
 * @returns 集計結果
 * @throws Rust 側のエラー（`{ code, message }`）、または応答の形が違う場合は TypeError
 */
export async function analyzeText(text: string): Promise<TextStats> {
  const response = await invoke<unknown>('analyze_text', { text });
  if (!isTextStats(response)) {
    throw new TypeError('analyze_text の応答の形が想定と違います');
  }
  return response;
}

/** invoke の失敗（Rust の AppError や Error）を画面に出す文にする。 */
export function toErrorMessage(error: unknown): string {
  if (isRecord(error) && typeof error.message === 'string') {
    return error.message;
  }
  return typeof error === 'string' ? error : '不明なエラーが発生しました';
}
