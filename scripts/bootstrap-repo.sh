#!/usr/bin/env bash
# テンプレートから作ったリポジトリに、テンプレートでは引き継がれない設定を入れる。
#   - Issue テンプレート・ワークフローが使うラベル
#   - ruleset「claude_rules」（デフォルトブランチ: PR 必須・承認 1 件・削除と force push 禁止、admin は bypass）
#
# 使い方: リポジトリのルートで ./scripts/bootstrap-repo.sh [owner/repo]
# 必要なもの: gh（gh auth login 済み）。ruleset の作成にはリポジトリの admin 権限が要る。
# 注意: private リポジトリの ruleset は GitHub Free では使えない（Pro / Team 以上が必要）。
set -euo pipefail

REPO="${1:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"
echo "対象: ${REPO}"

create_label() {
  gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force
}

create_label "claude-code"   "0E8A16" "Claude Codeで処理するタスク"
create_label "development"   "1D76DB" "新機能開発"
create_label "bug"           "D73A4A" "バグ修正"
create_label "investigation" "A2EEEF" "調査タスク"
create_label "rfc"           "D4C5F9" "提案・方式検討"
create_label "migration"     "FBCA04" "コード移行タスク"
create_label "in-progress"   "C5DEF5" "作業中"
create_label "needs-review"  "FEF2C0" "レビュー待ち"
create_label "ai-docs"       "7057FF" "AI向けドキュメント関連"
create_label "dependencies"  "0366D6" "依存関係の更新（Dependabot）"

if gh api "repos/${REPO}/rulesets" --jq '.[].name' | grep -qx "claude_rules"; then
  echo "ruleset claude_rules は既にあります。スキップします"
  exit 0
fi

# actor_id 5 = Repository admin ロール
gh api -X POST "repos/${REPO}/rulesets" --input - <<'JSON'
{
  "name": "claude_rules",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [
    { "actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always" }
  ],
  "conditions": {
    "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] }
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 1,
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": false
      }
    }
  ]
}
JSON
echo "ruleset claude_rules を作成しました"
