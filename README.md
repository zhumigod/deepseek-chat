# DeepSeek Chat — 周考技能项目

以 vibe coding 形式开发的 DeepSeek 聊天页面：React + FastAPI + MySQL，Docker 三容器部署。

## 功能

- 登录 / 注册（JWT）
- SSE 流式对话、Markdown 流式渲染（GFM + 代码高亮）
- 会话管理：列表 / 新建 / 重命名 / 删除
- 深度思考（推理过程折叠展示）、联网搜索（参考来源展示）
- 模型下拉切换：DeepSeek-V4.1-Flash / DeepSeek-V4-Pro
- 消息复制 / 重新生成 / 停止生成；余额展示 / 更换 API Key

## 快速开始（Docker，推荐）

```bash
cp .env.example .env        # 填写 DEEPSEEK_API_KEY（或登录后在页面左下角自带 Key）
docker compose up -d --build
# 访问 http://localhost
```

三容器：`frontend`(nginx:80) / `backend`(FastAPI:8000) / `db`(MySQL8，持久卷)。

## 本地开发

```bash
# 后端（需本地 MySQL，或临时用 sqlite：DATABASE_URL=sqlite:///./dev.db）
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev                 # http://localhost:5173，/api 已代理到 8000
```

## 配置（.env）

见 `.env.example`：`DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`JWT_SECRET`、
`MODEL_FLASH / MODEL_V4_PRO / MODEL_THINKING`（下拉框→真实模型映射）、
`SEARCH_PROVIDER`(auto/bing/duckduckgo/tavily/bocha) 及对应 Key；auto 默认 Bing→DuckDuckGo 回退。

## 测试

```bash
cd backend && python ../scripts/smoke_test.py   # 离线冒烟：stub LLM + sqlite，全链路断言（14 项）
cd frontend && npm run build                    # 前端编译验证
```

## 文档

- `docs/spec.md` 规格设计文件
- `docs/plan.md` 计划文档（任务/分支/验收）
- `docs/gitflow.md` 分支规范与远程 main 保护、PR 流程

## 考试要求对照

| 要求 | 落实 |
|---|---|
| React / FastAPI / MySQL 初始化配置 | frontend(Vite+React)、backend(FastAPI)、compose db(mysql:8) |
| 规格设计文件、计划文档 | docs/spec.md、docs/plan.md |
| gitflow：main/dev/feature，main 禁改禁推 | docs/gitflow.md + 实际 git 历史 + origin pre-receive 保护 |
| dev 推远程、PR 合 main | dev 已 push origin；PR 步骤见 gitflow.md（需远程平台账号） |
| Docker 容器化、前后端 Dockerfile、compose 三容器 | backend/Dockerfile、frontend/Dockerfile、docker-compose.yml |
| 登录注册 / SSE / 会话管理 / 思考 / 搜索 / Markdown / 模型切换 | 见功能列表与冒烟测试 |
