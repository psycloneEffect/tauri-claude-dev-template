import { analyzeText, toErrorMessage } from './api';

function query<T extends Element>(root: ParentNode, selector: string, type: new () => T): T {
  const element = root.querySelector(selector);
  if (!(element instanceof type)) {
    throw new Error(`要素が見つかりません: ${selector}`);
  }
  return element;
}

/** フォームの送信を集計処理につなぐ。 */
export function setupAnalyzeForm(root: ParentNode): void {
  const form = query(root, '#analyze-form', HTMLFormElement);
  const input = query(root, '#text', HTMLTextAreaElement);
  const button = query(root, '#analyze-form button', HTMLButtonElement);
  const result = query(root, '#result', HTMLElement);

  const submit = async (): Promise<void> => {
    button.disabled = true;
    result.dataset.state = 'loading';
    result.textContent = '集計中…';
    try {
      const { characters, words, lines } = await analyzeText(input.value);
      result.dataset.state = 'done';
      result.textContent = `文字数 ${String(characters)}・単語数 ${String(words)}・行数 ${String(lines)}`;
    } catch (error) {
      result.dataset.state = 'error';
      result.textContent = toErrorMessage(error);
    } finally {
      button.disabled = false;
    }
  };

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    void submit();
  });
}
