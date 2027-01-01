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

## サブエージェントへの委譲

この節はメインの会話（司令塔）向け。**サブエージェントとして呼ばれている場合は委譲せず、渡された仕事だけを自分で行う。**

指示の先頭の接頭辞で、対象の言語を指定できる。`py,rs:` のように組み合わせてもよい。接頭辞がなければ、変更が必要なファイルから判断する。

| 接頭辞 | 担当パス | エージェント |
| --- | --- | --- |
| `py:` | `python/` | `python-engineer` |
| `rs:` | `src-tauri/` | `rust-engineer` |
| `ts:` | `index.html`・`src/`・`test/`・`scripts/*.js`・ルートの設定 | `typescript-engineer` |
| `all:` | 上のすべて | 該当するもの |

言語をまたぐ役割として、契約を決める `contract-architect` と、食い違いを探す `cross-language-reviewer` がある。

1. **契約**: `contracts/` の形が変わる場合だけ、先に `contract-architect` に更新させる。終わるまで実装を始めない
2. **委譲**: 互いに依存しない担当は 1 つのメッセージで同時に起動する。同じファイルを複数の担当に編集させない
3. **検証**: 全員の完了後、`uv run --no-project .claude/poly/poly.py run check --lang <python|rust|typescript ...>` を自分で実行する。担当の報告だけで合格としない
4. **レビュー**: 契約を変えた場合や、2 言語以上で同じ仕様を実装した場合は `cross-language-reviewer` に確認させる
5. **差し戻し**: 失敗や指摘は、具体的な出力を添えて該当する担当に戻す。同じ問題が 2 回直らなければ、止めて状況を伝える
6. **報告**: 言語ごとの変更、検証結果、残った課題をまとめる

サブエージェントにはこの会話が見えない。毎回、目的・担当パス・従うべき契約・完了条件・対象外（他の担当が並行して変えているもの）を渡す。

1 言語の数行で済む修正や、コードについての質問は、委譲せずに直接対応してよい。

`poly.py` の終了コードは 0 = 合格、1 = 失敗、2 = 未検証あり。`UNVERIFIED` は確認できていない状態なので、合格として報告しない。
