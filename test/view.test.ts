import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import html from '../index.html?raw';
import { setupAnalyzeForm } from '../src/view';

function submitForm(): void {
  document.querySelector('form')?.dispatchEvent(new Event('submit', { cancelable: true }));
}

beforeEach(() => {
  const parsed = new DOMParser().parseFromString(html, 'text/html');
  document.body.replaceChildren(...parsed.querySelectorAll('main'));
  setupAnalyzeForm(document);
});

afterEach(() => {
  clearMocks();
});

describe('setupAnalyzeForm', () => {
  it('送信すると集計結果を表示する', async () => {
    mockIPC(() => ({ characters: 5, words: 1, lines: 1 }));
    submitForm();
    await vi.waitFor(() => {
      expect(document.querySelector('#result')?.textContent).toBe('文字数 5・単語数 1・行数 1');
    });
  });

  it('失敗するとエラー文を表示し、ボタンを戻す', async () => {
    mockIPC(() => {
      // eslint-disable-next-line @typescript-eslint/only-throw-error -- Rust の AppError は Error ではなくオブジェクトで届く
      throw { code: 'invalid_input', message: '入力が空です' };
    });
    submitForm();
    await vi.waitFor(() => {
      expect(document.querySelector('#result')?.textContent).toBe('入力が空です');
    });
    expect(document.querySelector('button')?.disabled).toBe(false);
  });
});
