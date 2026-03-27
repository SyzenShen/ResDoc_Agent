# Phase 1：仓库分析报告（Repo Audit）

本报告基于当前仓库真实代码结构整理，目标是：明确系统边界、主链路与扩展位，避免在后续接入 RAGFlow 时破坏“文件与权限真源”。

## 1. 实际技术栈

### 后端（主后端，MetaServe）

- Django：`file_project/`（通过 `manage.py` 启动）
- Django REST Framework：Token 认证 + JSON API
- 数据库：开发默认 PostgreSQL（`file_project/settings.py`），兼容 SQLite
- 文件存储：本地 `MEDIA_ROOT`（默认 `media/`）
- 外部能力（可选/非强依赖）：
  - NCBI E-utilities 下载（`file_upload/ncbi_client.py`，依赖 `requests`）
  - Cellxgene 调度（`file_upload/api_views.py`：启动外部进程 + `.h5ad` 预处理）

### 前端（主前端，MetaServe）

- Vue 3 + Vite：`frontend/`
- 状态管理：Pinia
- HTTP：axios
- 开发代理：`frontend/vite.config.js` 将 `/api`、`/file_download` 转发到后端 8020

### 仓库内的“第二套系统”（Django-Vue3-Admin）

仓库还包含 `Django-Vue3-Admin/`（独立的 Django4 + Vue3 Admin 脚手架），但它不是当前 `manage.py` 的启动入口。

可见的“轻度耦合”只有静态资源复用：`file_project/settings.py` 的 `STATICFILES_DIRS` 会在目录存在时引入 `Django-Vue3-Admin/backend/static`，用于本仓库部分 UI 资源直出。

结论：Phase 1 的本地开发基线以根目录 Django（`file_project`）为准；`Django-Vue3-Admin/` 暂不纳入运行链路，避免引入 MySQL/Celery 等额外复杂度。

## 2. 关键入口定位

- Django 后端入口：
  - 启动：`manage.py` → `file_project.settings`
  - 路由：`file_project/urls.py`
- Vue 前端入口：
  - `frontend/package.json`（Vite）
  - `frontend/src/main.js` / `frontend/src/App.vue`
- 数据库配置位置：
  - `file_project/settings.py`：`DB_*` / `DATABASE_URL`
- Docker / compose / env 配置：
  - 生产：`docker-compose.prod.yml`
  - 开发：`docker-compose.dev.yml`（Phase 1 新增，仅 Postgres）
  - 环境变量示例：`.env.example`（Phase 1 新增）
- 文件存储目录：
  - `MEDIA_ROOT`（默认 `media/`）
  - 上传路径：`file_upload/models.py` 的 `user_directory_path()` → `files/<user_id>/<uuid>.<ext>`
  - Cellxgene 目录：`CELLXGENE_DATA_DIR`（默认 `cellxgene_data/`）

## 3. 域模型与职责边界（用户/组织/项目/文件/权限）

### 3.1 用户与组织

- 用户模型：`authentication/models.py` → `CustomUser`（邮箱为登录名）
- 组织模型：`authentication/models.py` → `Organization`
- 组织成员关系：`authentication/models.py` → `Membership`（role: owner/admin/member/viewer）

认证相关 API（`file_project/urls.py` 挂载到 `/api/auth/`）：

- `POST /api/auth/register/`
- `POST /api/auth/login/`（签发 DRF Token）
- `POST /api/auth/logout/`（删除 Token）
- `GET /api/auth/profile/`
- 组织管理：`/api/auth/orgs/...`

### 3.2 文件与文件夹

- 文件夹：`file_upload/models.py` → `Folder`
  - 支持层级（parent/self）
  - 可关联 `organization`
  - `is_public` 控制公开可见
- 文件：`file_upload/models.py` → `File`
  - `access_level`: Public/Internal/Restricted（访问策略）
  - `extracted_metadata`: JSON（文件元数据抽取结果）
  - `search_vector`: Text（全文检索向量，目前为普通文本字段）
- 文件共享：`file_upload/models.py` → `FileShare`
  - 可共享给用户或组织
  - `can_download` / `can_edit_metadata` / `expires_at`

文件 API（`file_project/urls.py` 挂载到 `/api/files/`）：

- 列表/详情/上传/删除：`file_upload/api_urls.py`
- 分片上传：`/api/files/chunked/...`
- 下载：`/api/files/<id>/download/`
- 搜索/Facets/manifest/preview：`file_upload/search_views.py`
- 共享：`/api/files/shares/...`

### 3.3 下载任务

- `file_download/models.py` → `DownloadJob`
- API：`/api/downloads/...`（后台线程执行外部下载命令并通过日志轮询进度）

### 3.4 权限主链路（认证/鉴权/对象级权限）

认证方式：

- DRF Token（`Authorization: Token <token>`）
- 部分接口支持 querystring token（`file_upload/api_views.py` 的 `QueryTokenAuthentication`）用于下载/预览类场景

对象级权限核心实现：

- `file_upload/permission_utils.py`
  - Owner：永远可访问
  - Public：登录用户可访问
  - Internal：同组织可访问（或位于公开文件夹）
  - Restricted：必须命中有效 `FileShare`（用户共享或组织共享）

建议：后续任何“AI 衍生能力”必须复用该权限判定，避免出现“RAGFlow 检索结果泄露”。

## 4. 文件入库与交付链路（主业务流程）

### 4.1 入库（Upload）

- API：`POST /api/files/upload/` 或分片上传接口
- 落盘：Django `FileField` 写入 `MEDIA_ROOT/files/<user_id>/...`
- 入库记录：`file_upload.models.File` 保存元数据、checksum、search_vector
- 可选：上传后可发布到 Cellxgene（`.h5ad`）并启动外部进程

### 4.2 检索（Search）

- API：`GET /api/files/search/` + facets/suggestions
- 当前实现主要是：
  - 按字段模糊/精确过滤（project/organism/type 等）
  - `search_vector` 作为普通字段参与搜索（目前未接 PostgreSQL tsvector）

### 4.3 交付（Delivery / Download）

- 文件直接下载：`GET /api/files/<id>/download/`（受对象级权限控制）
- 任务式下载：`POST /api/downloads/start/`（产生 `DownloadJob`，日志轮询 `/api/downloads/status/`）
- Zero-copy Pipeline Access：`GET /api/files/manifest/` 返回可访问文件的绝对路径清单（用于计算侧直接读取）

## 5. 最适合插入 RAGFlow Connector 的位置

目标是把 RAGFlow 当作“衍生能力”，而不是系统真源。

推荐插入点（从更安全/更低耦合到更强一致性）：

1) `ml_interface` 作为统一 connector 网关（推荐）
   - 现状：`ml_interface/models.py` + `ml_interface/views.py` 已经是 ML 任务占位
   - 做法：新增 task_type（例如 `ragflow_ingest` / `ragflow_reindex` / `ragflow_query`）并在真正启用时由 worker/外部服务执行
   - 优点：不侵入 file_upload 的核心上传流程；能做幂等重试；便于后续替换 RAGFlow

2) 在“文件入库后”的事件点触发任务（次推荐）
   - 触发点候选：
     - `file_upload/api_views.py` 文件上传成功后创建 `MLTask`
     - `file_upload/models.py` 的 `File.save()` 在元数据齐备后创建 `MLTask`
   - 约束：不要在请求线程内同步调用 RAGFlow（会放大延迟/失败面）

3) 在“检索入口”做联邦检索（谨慎）
   - 位置：`file_upload/search_views.py`
   - 风险：权限过滤与召回排序会复杂化；需要严格的“先权限过滤后向量检索/或向量检索后再强过滤”的策略设计

## 6. 哪些地方不要动（避免破坏现有系统）

- 权限判定主链路：
  - `file_upload/permission_utils.py` 的策略不要随意改默认语义（Public/Internal/Restricted）
  - 所有新能力必须复用该判定
- 文件落盘与路径生成：
  - `file_upload/models.py` 的 `user_directory_path()` 不要改（会影响已存在文件路径）
- API 路由前缀：
  - `/api/auth/`、`/api/files/`、`/api/downloads/`、`/api/`（ml_interface）不要随意改，前端与测试页依赖较多
- Cellxgene 进程调度：
  - Phase 1 只保证不阻塞主链路；不要在未完善依赖前做“强绑定式改造”
- 仓库内 `Django-Vue3-Admin/`：
  - 不建议在 Phase 1 将其并入运行链路（会引入 MySQL/Redis/Celery 配置面）

## 7. Phase 1 已补齐的本地基线内容

- `.env.example`：统一放置 DB 与 AI 占位配置
- `docker-compose.dev.yml`：提供可复用的 Postgres 开发实例
- `file_project/settings.py`：开发默认 Postgres + AI 集成占位配置分组
