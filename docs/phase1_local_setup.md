# Phase 1：MetaServe 本地开发基线搭建

本文档面向“本地开发/联调”，目标是：不改变现有业务逻辑前提下，让后端 + 前端 + PostgreSQL 可以稳定跑起来，并为后续接入 RAGFlow 预留规范扩展位（仅占位，不接第三方服务）。

## 1. 环境要求

- Python 3.10+（建议 3.11）
- Node.js 18+（前端 Vite）
- Docker Desktop（仅用于启动 PostgreSQL，非必须但推荐）
- macOS / Linux（Windows 需自行适配路径与命令）

## 2. 仓库入口速览

- Django 后端入口：`manage.py`（使用 `file_project.settings`）
- Django 设置：`file_project/settings.py`
- Vue 前端入口：`frontend/`（Vite，`frontend/vite.config.js` 代理到后端）
- 本地开发 compose：`docker-compose.dev.yml`（仅 PostgreSQL）
- 文件存储目录：`media/`（默认），上传后的文件在 `media/files/<user_id>/...`
- Cellxgene 目录：`cellxgene_data/`（默认，可通过环境变量覆盖）

## 3. 推荐启动方式（PostgreSQL 作为默认开发数据库）

### 3.1 启动 PostgreSQL（Docker）

在仓库根目录执行：

```bash
docker compose -f docker-compose.dev.yml up -d
```

默认数据库参数（与后端默认一致）：

- DB：`metaserve`
- User：`metaserve`
- Password：`metaserve`
- Host：`127.0.0.1`
- Port：`5432`

### 3.2 启动后端（Django）

在仓库根目录：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

将示例环境变量复制为本地环境文件（你也可以直接 export 变量）：

```bash
cp .env.example .env
```

然后启动 Django（建议使用 8020，与前端代理配置一致）：

```bash
export $(cat .env | xargs) && python manage.py migrate
export $(cat .env | xargs) && python manage.py createsuperuser
export $(cat .env | xargs) && python manage.py runserver 0.0.0.0:8020
```

后端访问：

- Django Admin：`http://localhost:8020/admin/`
- REST API（认证/文件/下载/ML 占位）：`http://localhost:8020/api/...`

### 3.3 启动前端（Vue 3 / Vite）

在仓库根目录：

```bash
cd frontend
npm install
npm run dev -- --host --port 5173 --strictPort
```

前端访问：

- `http://localhost:5173`

说明：Vite 会将 `/api`、`/file_download` 代理到 `http://localhost:8020`（见 `frontend/vite.config.js`）。

## 4. SQLite 兼容说明（仅兼容，不作为默认）

后端默认使用 PostgreSQL。如需临时切到 SQLite（例如纯本地快速演示），在 `.env` 中设置：

```bash
DB_ENGINE=django.db.backends.sqlite3
```

并重新执行迁移：

```bash
export $(cat .env | xargs) && python manage.py migrate
```

## 5. 数据库初始化与默认账号

### 5.1 初始化步骤

```bash
export $(cat .env | xargs) && python manage.py migrate
```

### 5.2 创建管理员账号

```bash
export $(cat .env | xargs) && python manage.py createsuperuser
```

### 5.3 Token 认证（前端/脚本）

认证 API：

- 登录：`POST /api/auth/login/`（返回 `token`）
- 登出：`POST /api/auth/logout/`
- 用户信息：`GET /api/auth/profile/`

请求头示例：

```
Authorization: Token <token>
```

## 6. 常见报错排查

### 6.1 `psycopg2`/PostgreSQL 连接失败

现象：

- `django.db.utils.OperationalError: could not connect to server`

排查：

- 确认 `docker compose -f docker-compose.dev.yml ps` 中 db 为 healthy
- 检查 `.env` 中 `DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD`

### 6.2 迁移报错：`relation ... does not exist` / `No such table`

排查：

- 先执行 `python manage.py migrate`
- 切换数据库后需要重新 migrate（SQLite 与 PostgreSQL 的 db 文件不同）

### 6.3 前端接口 404/跨域

排查：

- 前端访问应走 `http://localhost:5173`，并通过代理访问后端
- 确保后端运行在 `8020`（或同步修改 `frontend/vite.config.js`）
- 确保 `.env` 中 `ALLOWED_HOSTS` 包含 `localhost,127.0.0.1`

### 6.4 Cellxgene 相关报错

说明：

- 本仓库将 Cellxgene 作为“外部进程”调度，默认端口 `5005`
- 生成 `.h5ad` 二维布局需要额外 Python 依赖（见后端返回的错误提示）

建议：

- 先完成“文件上传/权限/下载/搜索”主链路的本地联调
- Cellxgene 可在 Phase 2 再补齐本地依赖与自动化脚本

## 7. AI 集成占位配置（Phase 1 不启用）

后端已加入 AI 集成配置分组（仅占位，不会访问外部服务）：

- `AI_CONNECTOR_ENABLED`：是否启用连接器（默认 `false`）
- `RAGFLOW_BASE_URL`：RAGFlow 服务地址（占位）
- `RAGFLOW_API_KEY`：RAGFlow API Key（占位）
- `RAGFLOW_DEFAULT_DATASET`：默认数据集（占位）

建议 Phase 2 的做法：

- 将“入库/索引/检索”放在 `ml_interface` 中作为可插拔 connector
- 文件与权限仍以本系统为真源；RAGFlow 只做“衍生能力”
