# GitFlow 规范（Agent 必须严格遵守）

## 分支模型

- `main`：生产主分支。**禁止直接修改、提交、推送**；只接受来自 dev 的 PR 合并；禁止删除。
- `dev`：集成分支。所有 feature 完成后合并回 dev；功能开发完毕推送 dev 到远程。
- `feature/<task>`：任务分支，**一律基于 dev 新建**（如 feature/chat-sse），开发完毕合并回 dev 后删除。

```
main ──●──────────────────────────●(PR merge)
        \                        /
dev      ●──●──●──●──●──●──●──●──
            \   /  \   /
feature      ●─●    ●─●   ...
```

## 提交规范

- 格式：`<type>: <subject>`，type ∈ feat / fix / docs / chore / test / refactor。
- 合并使用 `--no-ff`，保留任务边界：`merge: feature/xxx → dev`。
- 禁止 force-push；禁止在 main 上产生任何开发提交。

## 标准流程（每个 task）

```bash
git checkout dev && git pull
git checkout -b feature/<task>
# ...开发、提交...
git checkout dev
git merge --no-ff feature/<task> -m "merge: feature/<task> → dev"
git branch -d feature/<task>
```

## 收尾流程

```bash
git push origin dev                 # 功能开发完毕推送 dev
# 在远程平台提交 PR: dev → main，评审通过后合并（main 只经 PR 更新）
```

## 远程仓库保护配置（main 不允许删除/推送，合并必须 PR）

GitHub（Web）：Settings → Branches → Add branch protection rule（`main`）：
- ✅ Require a pull request before merging
- ✅ Do not allow bypassing the above settings
- ✅ Restrict deletions（禁止删除分支）
- ✅ Lock branch / 禁止 force push；Rules 中禁止直接 push（仅允许 PR 合并）

GitHub（CLI 等价）：
```bash
gh api repos/{owner}/{repo}/branches/main/protection -X PUT \
  -f required_pull_request_reviews[required_approving_review_count]=0 \
  -F enforce_admins=true -F restrictions=null \
  -f required_status_checks=null -F allow_force_pushes=false -F allow_deletions=false
```

本仓库远程：`origin` = `https://github.com/zhumigod/deepseek-chat`，
已在 GitHub 设置 `main` 分支保护（Require a pull request before merging、
Enforce admins、禁止 force push、禁止删除分支），dev 可正常推送，main 仅经 PR 合并。

## 本仓库实际执行记录

见 `git log --graph --oneline --all`：main 仅初始基线；T1-T7 全部走
dev→feature→dev（--no-ff）；dev 已推送 origin；main 的最终合并须经 PR。
