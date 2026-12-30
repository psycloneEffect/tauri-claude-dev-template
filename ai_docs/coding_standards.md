# コーディング規約（TypeScript + Rust + Python）

3 言語を 1 つの Tauri アプリにまとめたプロジェクト。言語ごとの規約と、言語をまたぐときの約束を書く。

## ツール

| 言語 | 型検査 | Lint | Format | Test |
| --- | --- | --- | --- | --- |
| TypeScript | tsc（strict） | ESLint + typescript-eslint（`strictTypeChecked`） | Prettier | Vitest（jsdom） |
| Rust | rustc | Clippy（pedantic。`src-tauri/Cargo.toml` の `[lints]`） | rustfmt | `cargo test` |
| Python | mypy（strict） | Ruff（`python/pyproject.toml`） | Ruff formatter | pytest |

- まとめて実行: `npm run check`。言語別: `npm run check:web` / `check:rust` / `check:python`
- TypeScript は 6.0 系に固定している。typescript-eslint 8.79 の peerDependencies が `<6.1.0` のため。対応したら上げる
- Tauri は 2 系。3 系はアルファ版なので使わない

## 言語をまたぐ約束

- 役割: TypeScript は画面、Rust は入力の検証・OS とのやり取り・sidecar の起動、Python は計算処理だけを持つ
- 画面から Python を直接呼ばない。必ず Rust のコマンドを通す（`capabilities/` に shell の権限を足さない）
- Rust と Python の間は、JSON 1 行の要求に JSON 1 行の応答。形は `contracts/*.json` に置き、3 言語のテストが同じファイルを読む
- 形を変えるときは、先に `contracts/` を直し、落ちたテストに合わせて各言語を直す
- Python の標準出力は通信専用。`print` は使わない（Ruff の `T20` で検出）。ログは `sys.stderr` か `logging` に出す

## TypeScript

- `any`・型アサーション（`as`）・非 null アサーション（`!`）で型エラーを黙らせない
- `invoke` の戻り値は `unknown` で受け、型ガードで確かめてから使う。`invoke` は `src/api.ts` だけで呼ぶ
- 型だけの import は `import type`。関数・変数は camelCase、型は PascalCase、ファイルは kebab-case
- Promise は `await` するか、意図的に捨てる場合は `void` を付ける

## Rust

- `unsafe` は禁止（`unsafe_code = "forbid"`）。本体コードで `unwrap` / `expect` を使わない（テストでは可）
- コマンドは `src/commands.rs` に書き、`Result<_, AppError>` を返す。`lib.rs` の `generate_handler!` にも登録する
- `AppError` は画面に `{ code, message }` で届く。`message` には画面に出してよい内容だけを書き、詳細は標準エラーに出す
- 公開項目にはドキュメントコメントを書く。失敗しうる関数には `# Errors` 節を付ける

## Python

- PEP 8 に従い、関数の引数と戻り値には必ず型ヒントを付ける
- ドメインロジックは通信（`protocol.py`）から分離し、純粋関数として書く
- 要求の誤りは `RequestError` で返す。想定外の例外は捕まえない（プロセスが異常終了し、Rust が `sidecar_failed` にする）
- PyInstaller が検出できない動的 import を使うライブラリを足したら、`scripts/build-sidecar.js` に `--hidden-import` などを足す

## テスト

- 1 テスト 1 観点。TypeScript のテスト名は日本語、Rust・Python は英語の snake_case
- 言語内のロジックは単体テストで、Rust と Python のつなぎは `src-tauri/tests/sidecar.rs`（実際の sidecar を起動）で確かめる
- テストデータは架空のものにする（実在の個人情報を使わない）

## 依存パッケージ

| 言語 | 追加方法 | 一緒にコミットするもの |
| --- | --- | --- |
| TypeScript | `npm install <pkg>` | `package-lock.json` |
| Rust | `src-tauri/` で `cargo add <crate>` | `src-tauri/Cargo.lock` |
| Python | `python/` で `uv add <pkg>` | `python/uv.lock` |
