# アーキテクチャ

<!-- TODO: テンプレートから作成したら、サンプル（テキスト集計）の説明をプロジェクトの内容に書き換える。
     Claude Code は作業前にこのファイルを読む。 -->

## 概要

TODO: このアプリが何をするか（1〜3 行）。

## 技術スタック

| 分類 | 採用技術 | バージョン | 備考 |
| --- | --- | --- | --- |
| アプリ基盤 | Tauri 2 | `src-tauri/Cargo.toml`・`package.json` | 3 系はアルファ版のため使わない |
| 画面 | TypeScript 6.0（strict）+ Vite | `package.json`、Node.js 24（`.nvmrc`） | UI フレームワークなし |
| 本体 | Rust（stable、edition 2024） | `rust-toolchain.toml` | sidecar は tauri-plugin-shell で起動 |
| 計算処理 | Python 3.13 | `python/.python-version` | uv で管理し、PyInstaller で実行ファイルにする |
| Lint / Format | ESLint・Prettier / Clippy・rustfmt / Ruff・mypy | 各設定ファイル | |
| Test | Vitest / cargo test / pytest | | `contracts/` を 3 言語で共有 |

## ディレクトリ構成

```text
.
├── index.html / src/          # 画面（TypeScript）
├── test/                      # 画面のテスト
├── src-tauri/
│   ├── src/commands.rs        # 画面から呼ぶコマンド
│   ├── src/sidecar.rs         # Python との通信
│   ├── src/error.rs           # 画面に返すエラー
│   ├── tests/sidecar.rs       # 実際の sidecar を使う結合テスト
│   ├── capabilities/          # 画面に与える権限
│   ├── icons/
│   └── tauri.conf.json
├── python/
│   ├── src/sidecar/           # 計算処理（パッケージ名 sidecar）
│   ├── tests/
│   ├── entry.py               # PyInstaller の入口
│   └── pyproject.toml / uv.lock
├── contracts/                 # 言語間でやり取りする JSON の例（3 言語のテストが読む）
├── scripts/build-sidecar.js   # Python を実行ファイルにして src-tauri/binaries/ に置く
├── package.json / vite.config.ts / tsconfig.json / eslint.config.js
├── rust-toolchain.toml
├── .claude/
│   ├── agents/                # 言語ごとの担当などのサブエージェント
│   ├── poly/                  # 3 言語の検証をまとめて実行するスクリプト
│   └── rules/                 # 言語ごとのガードレール（対象のファイルを扱うときに読み込まれる）
├── .github/
│   ├── ISSUE_TEMPLATE/        # 開発・バグ・調査・RFC・移行
│   ├── workflows/             # ci.yml / build.yml / claude-code-support.yml
│   ├── dependabot.yml
│   └── pull_request_template.md
├── ai_docs/                   # Claude Code に渡す文脈と作業成果物
├── docs/                      # セットアップガイド
├── scripts/bootstrap-repo.sh  # ラベルと ruleset を作る
└── CLAUDE.md
```

## 処理の流れ

```text
画面（TypeScript）  --invoke-->  コマンド（Rust）  --JSON 1 行-->  sidecar（Python）
  src/view.ts                     src-tauri/src/commands.rs         python/src/sidecar/protocol.py
  src/api.ts                      src-tauri/src/sidecar.rs          python/src/sidecar/text_stats.py
```

1. `view.ts` がフォームの送信を受け、`api.ts` の `analyzeText` を呼ぶ
2. `commands.rs` の `analyze_text` が入力を検証する（空・1 MiB 超を弾く）
3. `sidecar.rs` の `call` が Python の実行ファイルを起動し、標準入力に要求を書く
4. `protocol.py` がコマンド名で処理を選び、標準出力に応答を書いて終了する
5. Rust が応答を型に変換して画面に返す。`api.ts` が形を確かめてから使う

## 設計判断

### Python は sidecar（別プロセスの実行ファイル）として同梱する

- PyInstaller で 1 つの実行ファイルにし、Tauri の `externalBin` で配布物に含める。利用者の PC に Python は要らない
- PyO3 で Rust に埋め込む方式もあるが、Python 本体と依存パッケージの同梱を自前で組む必要がある。sidecar は Tauri の標準機能で済み、Python が落ちてもアプリは落ちない
- 代わりに、配布物に Python 本体の分の容量が加わる

### 要求ごとに起動する

- 状態を持たず、終了待ちや再起動の管理が要らない
- 起動のたびに実行ファイルの展開が入る。重いライブラリの読み込みや高頻度の呼び出しで遅さが問題になったら、常駐させて 1 行ずつやり取りする方式に変える（変更は `sidecar.rs` と `main.py` に収まる）
- 制限時間（30 秒、`sidecar.rs` の `TIMEOUT`）を超えると起動したプロセスを終了させる。PyInstaller の 1 ファイル形式は子プロセスで Python を動かすため、OS によっては計算中の子プロセスが終わるまで残ることがある

## 制約・注意事項

- PyInstaller はクロスビルドできない。配布物は対象の OS / CPU ごとにビルドする（`.github/workflows/build.yml`）
- macOS の Universal バイナリ（`universal-apple-darwin`）は `scripts/build-sidecar.js` が対応していない
- 配布物への署名は設定していない。一般に配布するなら Windows のコード署名と macOS の署名・公証が必要
- 秘密情報をフロントエンド・Rust・Python のどこにも埋め込まない（配布物から取り出せる）
