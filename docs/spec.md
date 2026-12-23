# 规格设计文件（Spec）— DeepSeek 聊天页面

> 项目：2601B 第一周周考技能题 · 以 vibe coding 形式开发 DeepSeek 聊天页面
> 版本：v1.0 · 状态：已评审（Agent 按本规格实现）

## 1. 目标与范围

复刻 DeepSeek 官方聊天页的核心体验，交付一个可容器化部署的全栈应用：

- 用户登录 / 注册（JWT 会话）
- SSE 流式对话输出（逐字渲染）
- 会话管理：会话列表、新建会话、删除会话、重命名会话
- 深度思考（展示推理过程）、联网搜索（展示参考来源）
- Markdown 流式渲染（GFM 表格 / 代码高亮）
- 模型手动切换：下拉框 `DeepSeek-V4.1-Flash` / `DeepSeek-V4-Pro`
- 附加对齐参考图：消息「复制 / 重新生成」、侧栏「余额 / 更换 API Key」

不在范围：多模态输入、文件上传、移动端 App、国际化。

## 2. 技术栈

| 层 | 选型 | 说明 |
|---|---|---|
| 前端 | React 18 + Vite 5 + react-router-dom 6 | SPA |
| Markdown | react-markdown 9 + remark-gfm + react-syntax-highlighter | 流式重渲染 |
| 后端 | FastAPI + Uvicorn | 异步 SSE |
| ORM/DB | SQLAlchemy 2 + MySQL 8（pymysql） | utf8mb4 |
| 认证 | JWT(HS256) + PBKDF2-SHA256 密码散列 | 无明文密码 |
| LLM | DeepSeek 开放平台（OpenAI 兼容协议，httpx 流式） | 可配网关 |
| 搜索 | auto(Bing→DuckDuckGo 回退) / bing / duckduckgo / tavily / bocha | 环境变量选择 |
| 部署 | Docker + Docker Compose（frontend / backend / db 三容器） | nginx 反代 SSE |

## 3. 架构

```
浏览器(React SPA)
   │  /api/* (REST + SSE)
   ▼
nginx(frontend 容器, :80) ── 静态资源 + /api 反代(proxy_buffering off)
   ▼
FastAPI(backend 容器, :8000) ── httpx ──▶ DeepSeek API / 搜索提供方
   ▼
MySQL(db 容器, :3306)
```

## 4. 数据库规格（MySQL, utf8mb4）

- `users`: id PK, username VARCHAR(64) UNIQUE, password_hash VARCHAR(255), api_key VARCHAR(255) NULL, created_at
- `conversations`: id PK, user_id FK→users.id, title VARCHAR(128) DEFAULT '新会话', created_at, updated_at
- `messages`: id PK, conversation_id FK→conversations.id (CASCADE), role VARCHAR(16), content TEXT,
  reasoning TEXT NULL（深度思考过程）, sources JSON NULL（搜索来源）, model VARCHAR(64) NULL, created_at

级联：删除用户→会话→消息；删除会话→消息。

## 5. API 规格

统一前缀 `/api`；除 auth 外均需 `Authorization: Bearer <token>`；错误返回 `{detail}` + 4xx/5xx。

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /auth/register | {username(3-32), password(≥6)} → {token, username}；重名 400 |
| POST | /auth/login | 校验失败 401 → {token, username} |
| GET | /auth/me | {id, username, has_api_key} |
| PUT | /user/api-key | {api_key} 保存用户自带 Key（空串清除） |
| GET | /user/balance | 代理 DeepSeek 余额；无 Key/失败降级 {available:false, reason} |
| GET | /conversations | 当前用户会话列表，updated_at 倒序 |
| POST | /conversations | {title?} 新建，默认「新会话」 |
| PATCH | /conversations/{id} | {title(1-128)} 重命名 |
| DELETE | /conversations/{id} | 删除会话及消息 |
| GET | /conversations/{id}/messages | 消息正序列表 |
| POST | /conversations/{id}/chat | **SSE 流式对话**，见 §6 |
| GET | /health | 健康检查 |

越权访问他人会话一律 404。

## 6. SSE 协议（POST /conversations/{id}/chat）

请求体：`{content?, model: "flash"|"v4-pro", thinking: bool, search: bool, regenerate?: bool}`
响应：`text/event-stream`，每帧 `data: <json>\n\n`，帧类型按序：

| type | 载荷 | 含义 |
|---|---|---|
| start | {model, thinking, search} | 流开始 |
| search | {sources:[{title,url,snippet}], error?} | 联网搜索结果（开启 search 时） |
| reasoning | {delta} | 深度思考增量（开启 thinking 时） |
| content | {delta} | 正文增量（Markdown 流式渲染） |
| title | {title} | 首条消息自动命名会话（截取前 20 字） |
| done | {message_id} | 落库完成 |
| error | {message} | 失败（无 Key / 上游报错），流终止 |

行为规格：
- `regenerate=true`：删除最后一条 assistant 消息后基于最后一条 user 消息重流。
- 模型映射：`flash→MODEL_FLASH`、`v4-pro→MODEL_V4_PRO`（默认 deepseek-chat）；
  `thinking=true` 时改用 `MODEL_THINKING`（默认 deepseek-reasoner），透传 `reasoning_content`。
- 搜索开启时先检索，将来源注入 system 提示词要求标注序号；搜索失败不阻断对话，帧内带 error。
- 历史上下文取最近 20 条消息。
- 用户 Key 优先于服务端 `DEEPSEEK_API_KEY`。

## 7. 前端规格

- 路由：`/login`、`/register`、`/`（未登录重定向 /login）。
- 布局对齐参考图：左侧 260px 侧栏（品牌、＋新建对话、会话列表 hover 显示重命名/删除、底部余额+更换 API Key+退出）；
  右侧消息区（user 右对齐浅蓝气泡；assistant 全宽 Markdown）+ 底部输入卡片。
- 输入卡片：多行自适应 textarea（Enter 发送 / Shift+Enter 换行）、「深度思考」「联网搜索」胶囊开关（选中蓝底蓝字）、
  **模型下拉框**（DeepSeek-V4.1-Flash / DeepSeek-V4-Pro）、圆形发送按钮（流式中变为停止按钮，AbortController 中断）。
- 消息附加：深度思考折叠块（流式中自动展开）、参考来源胶囊链接、复制、末条 assistant「重新生成」。
- 弹窗：重命名、删除确认、更换 API Key。
- 流式渲染：每收到 content/reasoning 增量即更新 state，react-markdown 重渲染实现逐字 Markdown。

## 8. 安全与非功能

- 密码 PBKDF2-SHA256(100k 迭代+随机盐)；JWT 7 天过期；密钥仅环境变量注入，`.env` 不入库。
- 会话/消息全部做归属校验；SSE nginx 关闭缓冲、读超时 300s。
- 后端启动对 MySQL 重试等待（30×2s），配合 compose healthcheck。
- 容器：backend python:3.11-slim；frontend node:20-alpine 构建 + nginx:alpine 运行；db mysql:8.0 持久卷。

## 9. 验收标准

见 `docs/plan.md` 各任务验收项与 `scripts/smoke_test.py` 自动化冒烟（注册/登录/会话 CRUD/SSE/思考/搜索/重生成/余额/鉴权）。
