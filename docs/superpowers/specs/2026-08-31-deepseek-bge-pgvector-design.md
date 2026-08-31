# DeepSeek → BGE-small → pgvector 设计

## 目标

将 LinkEcho 的本地字符重叠检索升级为可配置的中文语义检索链路：语料导入时由 BGE-small 生成向量，写入 PostgreSQL/pgvector；请求检索时为用户文本生成查询向量，使用余弦距离返回候选；选中的可信语料继续交给服务端 DeepSeek 完成润色。

## 架构与数据流

```text
JSONL 语料
  → CorpusRecord 校验
  → BGEEmbeddingClient.encode()
  → Passage.embedding: Vector(512)
  → PostgreSQL + pgvector

用户文本
  → BGEEmbeddingClient.encode()
  → pgvector cosine distance
  → 候选片段
  → 服务端按 passage ID 读取
  → DeepSeekClient.polish()
  → 结构化润色结果
```

`EmbeddingClient` 是唯一的嵌入边界。默认实现使用 `BAAI/bge-small-zh-v1.5`，通过 `EMBEDDING_MODEL`、`EMBEDDING_DEVICE` 和 `EMBEDDING_BATCH_SIZE` 配置；模型延迟加载，避免导入模块或运行测试时立即下载模型。SQLite 测试可注入确定性 fake embedder，并使用 JSON 类型兼容测试数据库。

## 数据库与兼容性

- PostgreSQL 初始化时执行 `CREATE EXTENSION IF NOT EXISTS vector`，再创建表。
- pgvector 列维度固定为 512，和默认 BGE-small 中文模型一致；配置维度若不匹配，在启动/导入时明确报错。
- `import_passages` 保持按 `external_id` 幂等，并在传入 embedder 时只为新记录生成向量。
- 没有 embedder 的 SQLite 单元测试继续使用字符重叠 fallback；生产应用默认注入 BGE adapter，不静默退回字符检索。

## API 与错误处理

- `/api/retrieve` 使用服务端 embedding client 查询向量；缺少嵌入配置时返回可理解的 503。
- `/api/polish` 拒绝重复 passage ID，继续按服务器数据库记录解析 ID，不信任客户端正文。
- DeepSeek HTTP 错误、超时、无效 JSON 或缺字段统一映射为 502/503，避免泄漏内部 traceback。
- 保留用户文本不入库、不写日志；DeepSeek prompt 只在内存中组装。

## 测试与运行

- 单元测试覆盖 fake embedder 的向量生成、导入幂等、SQLite fallback、pgvector 查询表达式可构建、重复 ID、DeepSeek 上游错误。
- `backend` 测试配置固定 import path，使从仓库根目录和 `backend` 目录运行结果一致。
- `pyproject.toml` 固定 FastAPI/Starlette 兼容范围并加入 `pgvector` 与 `sentence-transformers`。
- Docker daemon 仅是实际 pgvector 集成验证所需；纯 Python 测试不依赖 Docker。
