# CLAUDE.md

Tauri（TypeScript + Rust + Python） プロジェクト。<!-- TODO: 何を作るプロジェクトかを 1 行で書く -->

## 最初に読むもの

- `ai_docs/architecture.md`: 構成・処理の流れ・制約
- `ai_docs/coding_standards.md`: コーディング規約
- `ai_docs/glossary.md`: ドメイン用語

## ガードレール

言語ごとの禁止事項と必須事項は `.claude/rules/` にある。Claude Code は、対象のファイルを読み書きしたときに該当するものを自動で読み込む。

| ファイル | 対象 |
| --- | --- |
| `.claude/rules/tauri.md` | `src-tauri/`・`src/`（IPC・権限・CSP・配布） |
| `.claude/rules/rust.md` | `src-tauri/` の Rust |
| `.claude/rules/typescript.md` | `src/`・`test/`・`scripts/*.js`・ルートの設定 |
| `.claude/rules/python.md` | `python/` |

- まだ読み込まれていなければ（設計だけをするとき、シェルでファイルを書き換えるときなど）、作業の前に該当するファイルを読む
- ガードレールがこのファイルや `ai_docs/coding_standards.md` と食い違うときは、このファイルと `coding_standards.md` を優先する。ただし Prohibited（禁止事項）は、ユーザーの明示的な指示がない限り緩めない
- 詳しい規則はここに書き足さず、`.claude/rules/` の該当するファイルを直す

## コマンド

```bash
npm ci                 # 依存パッケージのインストール（Rust と Python の分は初回実行時に入る）
npm run dev            # 開発用に起動（sidecar のビルドも行う）
npm run build          # 配布物を src-tauri/target/release/bundle/ に作る
npm run check          # 下の 3 つをまとめて実行
npm run check:web      # TypeScript: 型検査・ESLint・Prettier・Vitest・Vite build
npm run check:python   # Python: Ruff・mypy・pytest
npm run check:rust     # Rust: sidecar のビルド・rustfmt・Clippy・cargo test
npm run sidecar:build  # Python を実行ファイルにする（変更がなければ何もしない。-- --force で作り直す）
npm run format         # TypeScript の整形（Rust は cargo fmt、Python は uv run ruff format）
```

コミット前に、CI と同じチェック（下記「完了の条件」）をローカルで通す。

## 必ず守ること

- 画面から Python を直接呼ばない。必ず Rust のコマンドを通す（`src-tauri/capabilities/` に shell の権限を足さない）
- 言語をまたぐデータの形は `contracts/*.json` に置く。変えるときは先にここを直し、3 言語のテストを合わせる
- Python の標準出力は Rust との通信専用。`print` を使わない
- TypeScript: `any`・`as`・`!` で型エラーを黙らせない。`invoke` は `src/api.ts` だけで呼ぶ
- Rust: `unsafe` を使わない。本体コードで `unwrap` / `expect` を使わない
- Python: PEP 8 に従い、関数の引数と戻り値には必ず型ヒントを付ける
- 依存パッケージを追加したら、その言語のロックファイルも一緒にコミットする
- 秘密情報（APIキー・トークン・パスワード）や実在の個人情報を、コード・テスト・ログ・コミットに含めない
- `.github/workflows/` の変更、依存パッケージの追加は Issue で許可されたときだけ行う
- デフォルトブランチへ直接 push しない。作業はブランチを切って PR にする
- 作業成果物は `ai_docs/analysis/`・`ai_docs/suggestions/`・`ai_docs/fixes/` に `<Issue番号>-<概要>.md` で保存する

## 完了の条件

- `npm run check:web` が成功（tsc・ESLint・Prettier・Vitest・Vite build）
- `npm run check:python` が成功（Ruff・mypy・pytest）
- `npm run check:rust` が成功（sidecar のビルド・rustfmt・Clippy・cargo test）
