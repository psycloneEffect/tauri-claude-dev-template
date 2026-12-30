---
name: "🐛 バグ修正"
about: 既存機能の不具合を修正するタスク
title: "[BUG] "
labels: ["bug", "claude-code"]
assignees: []
---

## 🐛 問題の説明

<!-- 何が起きているか。期待する動作と実際の動作 -->

**期待する動作**:

**実際の動作**:

**再現手順**:

1.
2.

**再現データ・ログ**:

<!-- 個人情報や秘密情報は伏せる。実データは架空データに置き換えて貼る -->

```text

```

## 📂 影響範囲

<!-- 影響するモジュール・ファイルを列挙 -->
-

## 📑 出力契約(Claude必読)

- 修正前に原因の仮説と根拠を説明する
- 修正前に、不具合を再現する失敗テストを追加する
- 修正内容と影響範囲を報告する
- 不明点があれば推測せず質問する

## 📂 スコープ境界

**許可パス**:

- `src/`・`test/`（TypeScript）
- `src-tauri/`（Rust）
- `python/`（Python）
- `contracts/`
- `ai_docs/fixes/`

**禁止パス**:

- `.git/`
- `.github/workflows/`
- `node_modules/`
- `dist/`
- `src-tauri/target/`
- `src-tauri/binaries/`
- `package-lock.json・src-tauri/Cargo.lock・python/uv.lock（依存を追加するときだけ更新）`

※ 上記以外に変更が必要な場合はこのIssueで要承認

## 🛡️ 安全弁

- 修正は最小限にとどめ、無関係なリファクタリングをしない
- 5ファイル以上の変更が必要になったら、途中で報告して指示を待つ
- 本番環境へのデプロイ・リリースは行わない（人が実施する）

## 📋 Claude Code用タスク定義

- [ ] 再現テストの追加（失敗することを確認）
- [ ] 原因の特定
- [ ] 修正の実装
- [ ] `npm run check:web` が成功（tsc・ESLint・Prettier・Vitest・Vite build）
- [ ] `npm run check:python` が成功（Ruff・mypy・pytest）
- [ ] `npm run check:rust` が成功（sidecar のビルド・rustfmt・Clippy・cargo test）
- [ ] `ai_docs/fixes/<Issue番号>-<概要>.md` に原因と対処を記録

## 🧾 コミット規約

```text
fix(<scope>): [修正内容の簡潔な説明]

- 原因
- 対処

Closes #[Issue番号]
```

詳細: [Conventional Commits](https://www.conventionalcommits.org/)

## ⚠️ 注意事項

- [ ] `ai_docs/coding_standards.md` のルールに従う（Tauri（TypeScript + Rust + Python））
- [ ] 秘密情報（APIキー・トークン）や実在の個人情報をコード・テスト・ログにコミットしない

## ✅ 完了条件

- [ ] **CI が全てパス** ← 最優先
- [ ] 再現テストが追加され、修正後にパスする
- [ ] 既存テストが全てパスする
- [ ] 修正記録が `ai_docs/fixes/` にある
- [ ] 作業ログがこのIssueに記録されている

## 📝 作業ログ

<!-- Claude Codeの作業記録をここに記載 -->
