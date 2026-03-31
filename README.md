# ResDoc_Agent · 科研文件治理与分析智能体

ResDoc_Agent 面向科研团队的“文件治理与交付”场景：在权限感知的前提下，为科研文件与 Office 文档提供可定位、可问答、可引用、可导出的智能增强能力，并产出可交付的资料清单（manifest）。

本项目不定位为通用聊天机器人：所有智能输出都必须可回到 ResDoc_Agent 的文件页面核验引用依据，并支持形成可交付结果。

## 你能演示什么
- 项目智能问答：按项目范围提问，返回答案摘要 + 依据文件列表（可预览核验），并把依据文件加入待导出清单
- 文件知识解读：单文件“送入知识库”后生成解读；可查看/刷新同步状态与错误摘要
- 可交付 manifest：对选定文件集合导出 manifest，返回可下载/可预览链接（不暴露宿主机物理路径）

演示脚本与比赛材料骨架：
- [phase3_demo_script.md](docs/phase3_demo_script.md)
- [competition_user_manual.md](docs/competition_user_manual.md)

## 架构概览
```
Vue 3 (Vite)  ⇄  Django + DRF  ⇄  DB + Media Store
                    ↕
               rag_connector (RAGFlow adapter: mock/real)
```

- ResDoc_Agent（治理层）：文件、项目、组织、权限、预览/下载、manifest
- RAGFlow（能力层）：文档解析、知识库、检索、引用（当前默认 mock，可切 real）
- Connector（桥接层）：同步、映射、状态管理、权限过滤后的查询转发

## 本地开发运行（推荐 SQLite + mock）

### 1) 后端（Django，端口 8020）
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt

export DB_ENGINE=django.db.backends.sqlite3
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:8020
```

### 2) 前端（Vite，端口 5173）
```bash
cd frontend
npm install
npm run dev -- --host --port 5173 --strictPort
```

浏览器打开：`http://localhost:5173`

说明：
- 前端开发代理已配置：`/api/*` 会转发到 `http://localhost:8020`（见 [vite.config.js](frontend/vite.config.js)）
- 后端默认 DB_ENGINE 为 Postgres；本地无 Postgres 时请保持 `DB_ENGINE=django.db.backends.sqlite3`

## AI/RAG 模式切换（mock ↔ real）

默认 mock（无需外部依赖）：
```bash
export RAGFLOW_CLIENT_MODE=mock
```

切换为 real（预留对接点）：
```bash
export RAGFLOW_CLIENT_MODE=real
export AI_CONNECTOR_ENABLED=true
export RAGFLOW_BASE_URL="https://<your-ragflow>"
export RAGFLOW_API_KEY="<your-key>"
export RAGFLOW_DEFAULT_DATASET="demo"
```

当前 `rag_connector` 内部会优先读取 `RAGFLOW_CLIENT_MODE`；若未设置，则在 `AI_CONNECTOR_ENABLED=true` 且 `RAGFLOW_BASE_URL` 存在时自动进入 real 模式。

设计说明见：[phase2_rag_connector_design.md](docs/phase2_rag_connector_design.md)

## 关键接口（前端已接入）
- `POST /api/ai/sync-document`：输入 `file_id, dataset_name, parse_type`
- `GET /api/ai/bindings`：按 `project_id/file_id` 查询同步状态
- `POST /api/ai/query`：输入 `project_id, query, dataset_names(optional), file_ids(optional)`
- `POST /api/ai/export-manifest`：输入 `project_id, selected_file_ids`

## 最小演示路径（UI）
- Search Files：点击「对当前结果做 AI 总结」
- Files（Workspace）：点击「科研问答」→ 选择项目 → 提问 → 在依据文件中「加入清单」→ 导出 manifest
- 文件预览弹窗：点击「送入知识库」/「查看同步状态」/「AI解读本文档」

## 文档索引
- 权限体系：[PERMISSIONS.md](docs/PERMISSIONS.md)
- 部署指南：[DEPLOYMENT.md](docs/DEPLOYMENT.md)
- 本地搭建记录：[phase1_local_setup.md](docs/phase1_local_setup.md)
- Connector 设计：[phase2_rag_connector_design.md](docs/phase2_rag_connector_design.md)
- 演示脚本：[phase3_demo_script.md](docs/phase3_demo_script.md)
- 用户手册骨架：[competition_user_manual.md](docs/competition_user_manual.md)

## 辅助脚本
- 一键启动/停止（如脚本适配你的环境）：`scripts/start_services.sh` / `scripts/stop_services.sh`
- 后端最小闭环验证：`python3 scripts/phase2_smoke_test.py`

