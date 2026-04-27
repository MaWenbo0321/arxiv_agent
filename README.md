# arXivHelper

一个基于 LangChain 的智能 Agent，自动从 arXiv 检索、下载论文并存入 Neo4j 知识图谱，同时通过 memU 维护跨会话的长期记忆。

## 功能特性

- **自然语言检索**：直接描述需求，Agent 自动翻译成 arXiv 查询
- **日期过滤**：支持按发布时间范围筛选
- **自动存库**：搜索结果自动写入 Neo4j，论文/作者/分类形成关系图
- **去重写入**：使用 `MERGE` 语句，重复运行不产生脏数据
- **可选 PDF 下载**：按需下载原文到本地 `pdfs/` 目录
- **长期记忆**：通过 memU 记住用户偏好和历史查询，跨会话生效

## 技术栈

| 层 | 选型 |
|----|------|
| LLM | OpenAI 兼容格式 API（自定义 `base_url`） |
| Agent 框架 | LangChain + `create_tool_calling_agent` |
| 论文来源 | `arxiv` Python 库 |
| 图数据库 | Neo4j 5.x + `neo4j` 驱动 |
| 记忆系统 | memU (`memu-py`) |
| 数据验证 | Pydantic v2 |

## 前置要求

- Python **3.13+**
- Neo4j 5.x（本地或 Docker）
- 支持 OpenAI 格式的 API Key 和 Base URL

## 安装

```bash
# 克隆项目
git clone <your-repo-url>
cd arXivHelper

# 安装依赖
pip install -r requirements.txt

# 可选：memU 的 postgres 后端（持久化向量存储，推荐生产使用）
pip install "memu-py[postgres]"
```

## 配置

```bash
cp .env.example .env
```

编辑 `.env`：

```env
# LLM API（OpenAI 兼容格式）
OPENAI_API_BASE=https://your-api-endpoint/v1
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=your-model-name

# 嵌入模型（memU retrieve 使用）
EMBED_MODEL=text-embedding-3-small

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
```

## 启动 Neo4j

```bash
docker run -d \
  --name arxiv-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:5
```

浏览器访问 `http://localhost:7474` 可查看图数据库。

## memU 记忆系统

memU 是专为 24/7 常驻 Agent 设计的记忆框架，能从对话中自动提取结构化记忆（用户偏好、常用关键词、历史查询等），并在后续对话中主动注入相关上下文。

### 工作原理

```
每轮对话结束
    ↓
对话保存为 JSON → mem/conversations/{session_id}.json
    ↓
memorize()：memU 从对话中提取记忆条目（Items）并按主题归类（Categories）
    ↓
下次对话开始时，retrieve() 用当前输入检索相关记忆
    ↓
记忆片段注入 System Prompt，Agent 拥有"用户上下文"
```

### 存储后端

| 模式 | 说明 | 配置方式 |
|------|------|----------|
| **In-Memory** | 进程内存储，重启后丢失，适合快速测试 | 默认，无需额外配置 |
| **PostgreSQL + pgvector** | 持久化向量存储，推荐生产使用 | 见下方 |

**启动 PostgreSQL 后端（可选）：**

```bash
docker run -d \
  --name memu-postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=memu \
  -p 5432:5432 \
  pgvector/pgvector:pg16
```

### 记忆目录结构

```
mem/
├── conversations/     # 每次会话的对话历史（JSON），喂给 memorize()
└── output/            # memU 提取的结构化记忆（Markdown 格式）
```

### 两种检索模式

```python
# RAG 模式：嵌入向量检索，毫秒级响应
result = await service.retrieve(queries=[...], method="rag")

# LLM 模式：深度推理检索，秒级响应，适合复杂查询
result = await service.retrieve(queries=[...], method="llm")
```

本项目默认使用 `rag` 模式，如需更强的上下文推断可在 `memory/memu_client.py` 中修改。

### 无 memu-py 时的 Fallback

若 `memu-py` 未安装，系统自动切换为**本地 JSON 关键词匹配**模式，从最近 5 次会话中检索相关内容，功能受限但不影响基本使用。

## 启动

```bash
python main.py
```

## 使用示例

```
=== arXivHelper Agent ===
输入论文检索需求，输入 'exit' 退出

你: 搜索最近一周关于 graph neural network 的论文，最多 5 篇
Agent: 已找到 5 篇论文并存入数据库：
  - 3 篇属于 cs.LG，1 篇 cs.AI，1 篇 stat.ML
  - 最新一篇：《Scalable GNN Training with...》(2026-04-25)

你: 帮我获取 2301.00001 这篇论文的详情并下载 PDF
Agent: 已获取论文《Attention Is All You Need》详情并下载 PDF 至 pdfs/2301.00001.pdf

你: exit
已保存对话记忆，再见！
```

## Neo4j 图模型

```
(Author)-[:AUTHORED]->(Paper)-[:BELONGS_TO]->(Category)
```

| 节点 | 主要属性 |
|------|----------|
| `Paper` | `paper_id`, `title`, `abstract`, `published`, `pdf_url`, `pdf_path` |
| `Author` | `name` |
| `Category` | `name`（如 `cs.AI`, `stat.ML`） |

**示例 Cypher 查询：**

```cypher
-- 查看最近存入的 10 篇论文
MATCH (p:Paper) RETURN p ORDER BY p.published DESC LIMIT 10;

-- 查看某作者的所有论文
MATCH (a:Author {name: "Yann LeCun"})-[:AUTHORED]->(p:Paper) RETURN p;

-- 按分类统计论文数量
MATCH (p:Paper)-[:BELONGS_TO]->(c:Category)
RETURN c.name, count(p) AS total ORDER BY total DESC;
```

## 项目结构

```
arXivHelper/
├── main.py                  # 入口
├── config.py                # 配置读取（pydantic-settings）
├── requirements.txt
├── .env.example
├── models/
│   └── paper.py             # Paper / Author 数据模型
├── graph/
│   ├── schema.py            # Neo4j 约束 & 索引
│   └── client.py            # 连接池单例
├── tools/
│   ├── arxiv_search.py      # Tool: 搜索
│   ├── arxiv_fetch.py       # Tool: 精确获取 + 下载
│   └── neo4j_store.py       # Tool: 写入数据库
├── memory/
│   └── memu_client.py       # memU 封装
├── agent/
│   ├── prompts.py           # System Prompt
│   └── agent.py             # Agent 组装
├── mem/
│   ├── conversations/       # 对话历史（自动生成）
│   └── output/              # memU 记忆输出（自动生成）
└── pdfs/                    # 下载的 PDF（自动生成）
```
