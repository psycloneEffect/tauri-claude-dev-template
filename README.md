# tauri-claude-dev-template

AI駆動開発（Claude Code × Issue 駆動）用の **Tauri（TypeScript + Rust + Python）** リポジトリテンプレート。

画面を TypeScript、アプリ本体を Rust（Tauri 2）、計算処理を Python で書くデスクトップアプリの雛形。Python は実行ファイルにして同梱するため、利用者の PC に Python は要らない。サンプルとして、入力したテキストを Rust が検証し、Python が集計する画面が入っている。

## このテンプレートから新しいリポジトリを作る

```bash
gh repo create <新しいリポジトリ名> --private --template psycloneEffect/tauri-claude-dev-template --clone
cd <新しいリポジトリ名>

# ラベルと ruleset「claude_rules」を作る（テンプレートからは引き継がれないため）
./scripts/bootstrap-repo.sh
```

GitHub の画面から作る場合は「Use this template」→「Create a new repository」を使い、その後 `./scripts/bootstrap-repo.sh` を実行する。

### 作成後に書き換えるところ

- [ ] `src-tauri/tauri.conf.json` の `productName`・`identifier`（逆ドメイン形式。公開後は変えない）・ウィンドウの `title`
- [ ] `package.json` の `name`・`description`、`index.html` の `title`
- [ ] クレート名 `tauri-app`（`src-tauri/Cargo.toml`。ライブラリ名 `tauri_app_lib` を変えるなら `src/main.rs`・`tests/sidecar.rs` も）と、sidecar の名前 `python-sidecar`（`tauri.conf.json` の `externalBin`・`src-tauri/src/sidecar.rs`・`src-tauri/tests/sidecar.rs`・`scripts/build-sidecar.js`）。Linux の deb / rpm ではどちらも `/usr/bin/` に入るため、同じ名前のままだと他のアプリと衝突する
- [ ] アイコン: 1024px 四方の画像を用意し、`npm run tauri icon <画像>` で作り直す
- [ ] サンプルのテキスト集計（`src/`・`src-tauri/src/commands.rs`・`python/src/sidecar/text_stats.py`・`contracts/`）
- [ ] `CLAUDE.md` の 1 行目（何を作るプロジェクトか）
- [ ] `ai_docs/architecture.md`・`ai_docs/glossary.md` の `TODO`
- [ ] `.github/ISSUE_TEMPLATE/config.yml` の `OWNER/REPO`
- [ ] この `README.md`（プロジェクトの説明に置き換える）
- [ ] `LICENSE`（MIT）の著作権者と年。別のライセンスにする場合や公開しない場合は差し替えるか削除する

## 必要な環境

- Node.js 24 推奨（`.nvmrc`。22.22.2 以上で動作）
- [rustup](https://rustup.rs/)（ツールチェーンは `rust-toolchain.toml` に従って入る）
- [uv](https://docs.astral.sh/uv/)（Python 本体は `python/.python-version` に従って uv が用意する）
- OS ごとの Tauri の前提条件（[公式の Prerequisites](https://v2.tauri.app/start/prerequisites/)）。Windows は Microsoft C++ Build Tools と WebView2、macOS は Xcode Command Line Tools
- [GitHub CLI](https://cli.github.com/)（`bootstrap-repo.sh` で使う）

Debian / Ubuntu で必要なパッケージ:

```bash
sudo apt-get install -y build-essential file libayatana-appindicator3-dev librsvg2-dev libssl-dev libwebkit2gtk-4.1-dev libxdo-dev patchelf
```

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

## 構成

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
│   └── poly/                  # 3 言語の検証をまとめて実行するスクリプト
├── .github/
│   ├── ISSUE_TEMPLATE/        # 開発・バグ・調査・RFC・移行
│   ├── workflows/             # ci.yml / claude-code-support.yml
│   ├── dependabot.yml
│   └── pull_request_template.md
├── ai_docs/                   # Claude Code に渡す文脈と作業成果物
├── docs/                      # ワークフローのガイドと Issue 例
├── scripts/bootstrap-repo.sh  # ラベルと ruleset を作る
├── .claude/rules/             # 言語ごとのガードレール（対象のファイルを扱うときに読み込まれる）
└── CLAUDE.md
```

処理の流れと設計判断（Python を sidecar にした理由など）は [`ai_docs/architecture.md`](ai_docs/architecture.md) にある。

### コマンドを増やす手順

1. `contracts/` に要求と応答の例を JSON で置く（Python のテストは自動でこのファイルを読む）
2. `python/src/sidecar/` に処理を書き、`protocol.py` の `HANDLERS` に登録する
3. `src-tauri/src/commands.rs` にコマンドを書き、`lib.rs` の `generate_handler!` に登録する
4. `src/api.ts` に呼び出しと応答の型ガードを書く

## サブエージェントで 3 言語をまとめて変更する

Claude Code への指示の先頭に接頭辞を付けると、言語ごとの担当サブエージェントに並行して任せられる。手順は `CLAUDE.md` の「サブエージェントへの委譲」にある。

```text
all: テキスト集計に段落数を追加して画面に表示して
py,rs: 標準エラーに出すログの形式を揃えて
ts: 集計結果の表示を表形式にして
```

検証は次のコマンドでまとめて実行できる。`run check` の内容は `npm run check` と同じで、失敗と未検証（ツールがないなど）を言語とタスクごとに分けて表示する。

```bash
uv run --no-project .claude/poly/poly.py run check                # 3 言語の検証
uv run --no-project .claude/poly/poly.py run check --lang python  # 言語を限定
uv run --no-project .claude/poly/poly.py doctor                   # 設定の食い違いを検査
```

`package.json` の `check:*` を変えたら、`.claude/poly/languages.json` も合わせる。言語を増やすときは、`languages.json`、`.claude/agents/<言語>-engineer.md`、`CLAUDE.md` の表に追加し、`doctor` で確認する。

## CI と配布物のビルド

| ワークフロー | いつ動くか | 内容 |
| --- | --- | --- |
| `ci.yml` | PR と main への push | 3 言語の lint / format / 型検査 / テスト（Ubuntu） |
| `build.yml` | 手動実行と `v*` タグの push | Windows・macOS・Linux の配布物を作り、Artifacts に置く |
| `claude-code-support.yml` | `claude/` ブランチの PR | ラベル付けと関連 Issue への通知 |

private リポジトリでは Actions の無料枠を消費し、Windows と macOS は Linux より消費が大きい。そのため `build.yml` は PR では動かない。

## ガードレール

言語ごとの禁止事項と必須事項を `.claude/rules/` に分けて置いている。各ファイルの先頭の `paths` に一致するファイルを Claude Code が読み書きしたときだけ読み込まれるため、`CLAUDE.md` には参照だけを書く（`@` で取り込むと、対象外の作業でも毎回読み込まれる）。

- ディレクトリ構成を変えたら `paths` も直す。一致しなくなったガードレールは、エラーが出ないまま読み込まれなくなる
- 使わない言語のファイルは削除し、`CLAUDE.md` の表からも外す
- 規則を変えたら、ファイル内のバージョンと変更履歴も更新する

## 補足

- 配布物に署名はしていない。一般に配布する場合は `ai_docs/architecture.md` の制約を参照
- ruleset は private リポジトリでは GitHub Pro / Team 以上が必要。Free プランの private リポジトリでは `bootstrap-repo.sh` の ruleset 作成が失敗する（ラベルは作られる）
- ワークフローの考え方は [Claude Code × GitHub Issue 駆動の AI 開発（Qiita）](https://qiita.com/kiyotaman/items/87a5a9ddc88db64f78ac) を下敷きにしている
