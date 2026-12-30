import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { afterEach, describe, expect, it } from 'vitest';

import contract from '../contracts/analyze-text.json';
import { analyzeText, isTextStats, toErrorMessage } from '../src/api';

afterEach(() => {
  clearMocks();
});

describe('analyzeText', () => {
  it('契約どおりの引数で analyze_text を呼び、集計結果を返す', async () => {
    const calls: unknown[] = [];
    mockIPC((command, args) => {
      calls.push({ command, payload: args });
      return contract.response.data;
    });

    await expect(analyzeText(contract.request.payload.text)).resolves.toEqual(
      contract.response.data,
    );
    expect(calls).toEqual([contract.request]);
  });

  it('応答の形が違うと TypeError', async () => {
    mockIPC(() => ({ characters: '19' }));
    await expect(analyzeText('a')).rejects.toThrow(TypeError);
  });
});

describe('isTextStats', () => {
  it.each([null, 'text', {}, { characters: 1, words: 1 }])('%j を弾く', (value) => {
    expect(isTextStats(value)).toBe(false);
  });
});

describe('toErrorMessage', () => {
  it.each([
    [{ code: 'invalid_input', message: '入力が空です' }, '入力が空です'],
    ['文字列のエラー', '文字列のエラー'],
    [undefined, '不明なエラーが発生しました'],
  ])('%j を文にする', (error, expected) => {
    expect(toErrorMessage(error)).toBe(expected);
  });
});
