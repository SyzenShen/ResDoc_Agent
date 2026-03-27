# Phase 2：RAG Connector 设计与最小闭环

## 模块结构
- Django App：`rag_connector`
  - `models.py`：DocumentKnowledgeBinding、AiQueryLog
  - `serializers.py`：API 序列化
  - `services/ragflow_client.py`：RAGFlow 适配器（mock/real 双模式）
  - `services/manifest_utils.py`：manifest 路径构建
  - `views.py`：API 控制器
  - `urls.py`：路由绑定到 `/api/ai/`

## 数据流
- 同步（sync-document）
  - 权限校验（MetaServe 对象级权限）
  - 生成/更新 DocumentKnowledgeBinding（含快照与 doc_hash）
  - 通过 adapter 上传文件 → 绑定数据集 → 触发解析
  - 返回绑定状态（queued/running/error）
- 查询（query）
  - 按项目过滤文件集合
  - 逐个对象级权限校验
  - 选择待检索的数据集集合
  - 调用 adapter 检索，返回统一 answer 与 cited_file_ids（不泄露物理路径）
- manifest 导出（export-manifest）
  - 校验 selected_file_ids 的对象级权限
  - 构建路径列表并返回
  - 记录 AiQueryLog
- 绑定列表（bindings）
  - 支持按 file 或 project 过滤
  - 对象级权限校验后返回

## API 说明
- `POST /api/ai/sync-document`
  - 入参：`file_id, dataset_name, parse_type`
  - 返回：DocumentKnowledgeBinding 序列化
- `POST /api/ai/query`
  - 入参：`project_id, query, dataset_names(optional)`
  - 返回：`answer, cited_file_ids`
- `POST /api/ai/export-manifest`
  - 入参：`project_id, selected_file_ids`
  - 返回：`paths[]`
- `GET /api/ai/bindings`
  - 入参：`file_id(optional), project_id(optional)`
  - 返回：DocumentKnowledgeBinding 列表

## mock/real 模式切换
- 通过环境变量或后端配置确定模式
  - `RAGFLOW_CLIENT_MODE=mock|real`
  - 或 `AI_INTEGRATION.enabled=true` 且提供 `ragflow.base_url`、`ragflow.api_key` 时为 real 模式
- mock 模式返回固定结构，支持演示与联调

## 环境变量与对接
- 启用与配置位置：`file_project/settings.py` 中 `AI_INTEGRATION`
  - `AI_CONNECTOR_ENABLED`
  - `RAGFLOW_BASE_URL`
  - `RAGFLOW_API_KEY`
  - `RAGFLOW_DEFAULT_DATASET`
- 后续接真实 RAGFlow 时需要：
  - 在 `services/ragflow_client.py` 填写真实 HTTP 请求逻辑
  - 对 `upload_file_to_filesystem/link_file_to_dataset/trigger_parse/query_dataset` 方法增加认证、超时、重试等

## 权限落实
- 所有 API 使用 DRF Token 认证
- 对象级权限复用 `file_upload/permission_utils.py`
- 查询与同步均需先通过权限校验，返回结果不包含物理路径

## 测试与验证
- `scripts/phase2_smoke_test.py`
  - 创建或更新 binding
  - 调用 mock 查询
  - 构建 manifest 路径并输出

