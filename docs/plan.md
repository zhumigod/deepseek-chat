# 计划文档（Plan）— DeepSeek 聊天页面

> 配套规格：`docs/spec.md` · 分支规范：`docs/gitflow.md`
> 执行方式：vibe coding，Agent 严格按 gitflow 在 feature 分支开发，逐任务合并 dev。

## 任务分解与顺序

| # | 任务 | 分支（基于 dev） | 产出 | 验收 |
|---|---|---|---|---|
| T1 | 项目初始化与规格/计划 | feature/project-init | 目录骨架、.gitignore、.env.example、docs 三件套 | 前后端工程可初始化；规格/计划/gitflow 文档齐备 |
| T2 | 后端基础与认证 | feature/backend-auth | FastAPI 骨架、配置、SQLAlchemy 模型、注册/登录/JWT、用户 Key/余额 | 注册重名 400；错密码 401；无 token 401；余额降级正常 |
| T3 | 会话管理 API | feature/conversations | 会话列表/新建/重命名/删除、消息列表 | CRUD 正常；越权 404；删除级联消息 |
| T4 | SSE 流式对话 | feature/chat-sse | DeepSeek 流式客户端、搜索服务、chat SSE（思考/搜索/模型切换/重生成） | 帧序 start→search→reasoning→content→done；落库含 reasoning/sources；自动命名 |
| T5 | 前端认证页 | feature/frontend-auth | Vite+React 初始化、路由守卫、登录/注册页、api 封装 | 登录/注册跳转 /；401 自动回登录页 |
| T6 | 前端聊天页 | feature/frontend-chat | 侧栏会话管理、消息流、Markdown 流式、思考/搜索开关、模型下拉、复制/重生成、Key 弹窗 | 对齐参考图；流式逐字渲染；开关/下拉/弹窗可用 |
| T7 | 容器化部署 | feature/docker | 前后端 Dockerfile、nginx.conf、docker-compose 三容器编排 | compose config 校验通过；nginx SSE 透传配置正确 |

依赖：T2→T3→T4；T5→T6；T7 最后。T1 先行。

## 里程碑

1. M1（T1-T4）：后端 API 全通，冒烟脚本绿。
2. M2（T5-T6）：前端 build 通过，页面功能对齐参考图。
3. M3（T7）：Docker 编排就绪，推送 dev、提 PR 合 main（见 gitflow.md）。

## 测试计划

- 自动化冒烟：`scripts/smoke_test.py`（sqlite + 本地 stub LLM，覆盖鉴权/CRUD/SSE/思考/搜索/重生成/余额）。
  运行：`cd backend && pip install -r requirements.txt && python ../scripts/smoke_test.py`
- 前端：`npm install && npm run build` 编译验证；联调 `npm run dev` + `uvicorn app.main:app`。
- 部署：`docker compose up -d --build` 后访问 http://localhost 走全流程。
- 真实 Key 联调：.env 填 DEEPSEEK_API_KEY 或页面「更换 API Key」，验证真实流式/思考/搜索。

## 风险与对策

| 风险 | 对策 |
|---|---|
| 无 DeepSeek Key / 网络受限 | 用户自带 Key 入口 + 服务端兜底；搜索三提供方可切换；错误帧友好提示不白屏 |
| MySQL 容器启动慢 | healthcheck + 后端启动重试 |
| SSE 被 nginx 缓冲 | proxy_buffering off / X-Accel-Buffering no |
| 主分支被误改 | gitflow 规范 + 远程保护（main 禁推送/禁删除，仅 PR 合并） |
