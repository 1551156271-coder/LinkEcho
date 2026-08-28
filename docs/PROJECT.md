# LinkEcho 项目管理文档

## 1. 项目目标

LinkEcho 是一个中文文学润色工具。用户提交随笔、日记或感想后，系统先理解文本的情绪与主题，从朱自清语料库检索相关段落；用户勾选想借鉴的片段后，系统输出一份保留原意、具有朱自清式现代白话散文气质的润色稿与修改说明。

第一版只支持朱自清、中文输入输出、无账号、默认不保存用户原文或生成结果。

## 2. 已确认的产品决策

- 作家与文库：朱自清；首批试验语料为《背影》《荷塘月色》《匆匆》。
- 生成模型：DeepSeek API；在服务端调用，密钥只存在于环境变量。
- 交互：两阶段流程——检索候选片段、用户勾选、最终润色。
- 润色要求：深度润色但不改变人物、事实、时间、关系与情绪核心。
- RAG：模型生成隐藏检索计划；后端混合检索、重排去重；前端只展示候选片段，不展示内部查询问题。
- 隐私：浏览器状态保留当前输入；后端不把用户文本写入数据库或日志。

## 3. 技术架构

```text
Next.js + TypeScript 前端
        ↓ HTTP
FastAPI RAG 服务
  ├─ DeepSeek 生成适配器
  ├─ 检索计划、混合检索、重排、润色编排
  └─ PostgreSQL + pgvector
        ↑
Python 语料导入脚本
```

- `frontend/`：原文编辑、候选来源卡片、勾选状态、润色结果与来源展示。
- `backend/`：定义 `/health`、`/api/retrieve`、`/api/polish` API；验证请求和模型结构化响应。
- `infra/`：本地 PostgreSQL + pgvector 的 Docker Compose 配置。
- `data/zhuziqing/`：已审核的 JSONL 语料与风格档案，作为导入源。
- `scripts/`：将 JSONL 切分、嵌入、导入数据库的可重复任务。

## 4. 核心接口

- `POST /api/retrieve`：接收 `{ text }`，返回候选片段 `{ id, workTitle, excerpt, sourceUrl, reason }[]`。
- `POST /api/polish`：接收 `{ text, passageIds }`，服务端按 ID 读取可信语料，返回 `{ polishedText, changeNotes, sources }`。
- `GET /health`：返回服务与数据库连接状态。

## 5. 数据与合规规则

- `works` 保存作品、作者、发表年代、来源 URL 与许可备注。
- `passages` 保存段落正文、作品外键、来源定位和嵌入向量。
- 用户文本不会写入 `works`、`passages` 或持久化会话表。
- 输出页必须显示已选来源的作品名与作者；生成提示禁止复述或拼接来源原句。
- 新增语料前必须记录来源、修订版本、许可依据和署名方式。

## 6. 开发与运行

- 前端：`pnpm.cmd --dir frontend dev`
- 后端：`.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000`
- 数据库：`docker compose -f infra/docker-compose.yml up -d`
- 导入语料：`.\\.venv\\Scripts\\python.exe scripts\\import_zhuziqing.py`
- 后端测试：`.\\.venv\\Scripts\\python.exe -m pytest backend/tests -q`
- 前端检查：`pnpm.cmd --dir frontend lint`

Windows PowerShell 当前的 `npm.ps1` 不可用；统一使用 `pnpm.cmd` 或 `npm.cmd`，不要使用裸 `npm`。

## 7. 里程碑与状态

| 阶段 | 交付物 | 状态 |
|---|---|---|
| P0 | 朱自清试验语料、风格档案、项目文档 | 已完成 |
| P1 | Docker 数据库、FastAPI 健康检查与数据模型 | 已完成（待本机 Docker daemon 启动后做真实库验证） |
| P2 | 语料导入与检索 API | 已完成（单元测试使用内存数据库） |
| P3 | Next.js 两阶段写作界面 | 已完成（基础交互） |
| P4 | DeepSeek 编排、端到端验证与部署说明 | 进行中 |

## 8. 当前风险与下一步

- 当前库已扩充为 494 个段落、覆盖 44 个朱自清作品页；仍需继续人工审核段落边界、补充题材标签并复核来源与许可后再公开部署。
- DeepSeek 的生成模型与嵌入模型应经由独立适配器配置，避免耦合供应商。
- 本机 Docker daemon 当前未启动，因此还没有执行 PostgreSQL 实例的真实导入；启动 Docker Desktop 后按上方命令即可继续。
- 下一步：配置 `DEEPSEEK_API_KEY`，启动数据库并做真实的检索→润色端到端验证。
