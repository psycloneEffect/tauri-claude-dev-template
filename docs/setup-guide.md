# セットアップガイド

このテンプレートから作ったリポジトリで、Issue 駆動の AI 開発ワークフローを始めるまでの手順。

## 前提条件

- [Claude Code](https://docs.claude.com/en/docs/claude-code)
- [GitHub CLI](https://cli.github.com/)（`gh auth login` 済み）
- Git
- 言語のツールチェーン（リポジトリ直下の `README.md`「必要な環境」を参照）

## ステップ1: リポジトリの作成

```bash
gh repo create <新しいリポジトリ名> --private --template <owner>/<テンプレートリポジトリ名> --clone
cd <新しいリポジトリ名>
```

GitHub の画面からは「Use this template」→「Create a new repository」。

## ステップ2: ラベルと ruleset の作成

ラベルと ruleset はテンプレートから引き継がれない。スクリプトで作る:

```bash
./scripts/bootstrap-repo.sh
```

作られるもの:

- ラベル: `claude-code`・`development`・`bug`・`investigation`・`rfc`・`migration`・`in-progress`・`needs-review`・`ai-docs`・`dependencies`
- ruleset `claude_rules`: デフォルトブランチに対して PR 必須（承認 1 件）、ブランチ削除と force push を禁止。Repository admin は bypass できる

既存リポジトリのラベルをそのまま写したい場合は `gh label clone <owner>/<元リポジトリ>` も使える。

CI を必須チェックにしたい場合は、ruleset に `required_status_checks`（コンテキスト `lint-and-test`）を追加する。

## ステップ3: GitHub Projects の設定（任意）

タスクを可視化したい場合はボードを作る:

```bash
gh project create --owner "@me" --title "Claude Code Tasks"
```

`claude-code-support.yml` は Project への自動追加をしない（PAT が必要なため）。必要なら Project の自動化設定（Auto-add）を使う。

## ステップ4: ai_docs/ のカスタマイズ

**最重要**。Claude Code はここからプロジェクトの文脈を読む。

| ファイル | 書くこと |
| --- | --- |
| `architecture.md` | 技術スタック、ディレクトリ構成、処理の流れ、設計原則、制約 |
| `coding_standards.md` | 言語ごとの規約は記入済み。プロジェクト固有のルールを追記する |
| `glossary.md` | ドメイン用語、略語、コード上の名前との対応 |
| `migration_guide.md` | 移行作業が発生したら `migration_guide.md.template` からコピーして作る |

```bash
git add ai_docs CLAUDE.md
git commit -m "docs(ai-docs): customize for project"
```

## ステップ5: 動作確認

1. Issue テンプレート（例: 「⚙️ 汎用開発タスク」）から Issue を作る
2. Claude Code で Issue を読ませて作業させる（例: `gh issue view 1` の内容を渡す）
3. `claude/` で始まるブランチから PR を作ると、`claude-code-support.yml` がラベルを付け、本文の `Closes #1` の Issue に通知する
4. CI（`lint-and-test`）が通ることを確認する

## トラブルシューティング

### GitHub Actions が実行されない

`Settings` → `Actions` → `General` で Actions が許可されているか確認する。

### Claude Code が ai_docs/ を参照しない

Issue の「制約・注意事項」で、読むべきファイルを明示する:

```markdown
## ⚠️ 制約・注意事項
- [ ] `ai_docs/architecture.md` を参照
- [ ] `ai_docs/coding_standards.md` に従う
```

### CI が失敗する

`CLAUDE.md` の「完了の条件」にあるコマンドをローカルで実行し、同じエラーが出るか確認する。

## 次のステップ

- [クイックスタート](quickstart.md)
- [ベストプラクティス](best-practices.md)
- [サンプル Issue](examples/example-issue-migration.md)
