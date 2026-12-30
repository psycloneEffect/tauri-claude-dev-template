---
name: "🔄 コード移行・アップグレードタスク"
about: レガシーコードの移行や依存関係のアップグレードを行うタスク
title: "[MIGRATE] "
labels: ["migration", "claude-code"]
assignees: []
---

## 🎯 目的
<!-- 何のための移行か、目指すゴールを記載 -->

## 📦 対象
<!-- 移行対象のファイル、ディレクトリ、パッケージなど -->
- **対象パス**:
- **ファイル拡張子**:
- **パッケージ**:

## 📋 Claude Code用タスク定義

### 環境準備
- [ ] 対象ファイルの洗い出し
- [ ] バックアップブランチの作成確認
- [ ] 依存関係の確認

### 実装
- [ ] コード変換の実施
- [ ] 構文エラーの修正
- [ ] 警告の解消
- [ ] テストコードの更新

### 完了処理
- [ ] `npm run check:web` が成功（tsc・ESLint・Prettier・Vitest・Vite build）
- [ ] `npm run check:python` が成功（Ruff・mypy・pytest）
- [ ] `npm run check:rust` が成功（sidecar のビルド・rustfmt・Clippy・cargo test）
- [ ] コミット作成

## 📑 出力契約(Claude必読)
- ファイル変更時は変更内容の概要を報告
- エラー発生時は必ず報告して停止
- 不明な仕様があれば推測せず質問

## 📂 スコープ境界
**許可パス**:
<!-- Claude Codeが変更してよいパス -->
-

**禁止パス**:
<!-- 絶対に変更してはいけないパス -->
- `.git/`
- `.github/workflows/`
- `node_modules/`
- `dist/`
- `src-tauri/target/`
- `src-tauri/binaries/`
- `package-lock.json・src-tauri/Cargo.lock・python/uv.lock（依存を追加するときだけ更新）`

## 🧾 コミット規約
```
feat(migration): [対象]を[変更内容]に移行

- 変更の詳細1
- 変更の詳細2
```

詳細: [Conventional Commits](https://www.conventionalcommits.org/)

## 🛡️ 安全弁
- 1つのファイルに複数の大きな変更がある場合は段階的にコミット
- 10ファイル以上変更する場合は途中経過を報告

## ⚠️ 制約・注意事項
- [ ] `ai_docs/coding_standards.md` のルールに従う（Tauri（TypeScript + Rust + Python））
- [ ] 秘密情報（APIキー・トークン）や実在の個人情報をコード・テスト・ログにコミットしない
<!-- プロジェクト固有の制約や注意事項を追記 -->

## ✅ 完了条件
- [ ] **CI/CDが全てパス** ← 最優先
- [ ] 全ての対象ファイルが移行完了
- [ ] 既存機能が全て動作
- [ ] テストカバレッジが低下していない
- [ ] ドキュメントが更新されている（必要に応じて）
- [ ] 作業ログがこのIssueに記録されている

## 📝 作業ログ
<!-- Claude Codeの作業記録をここに記載 -->
