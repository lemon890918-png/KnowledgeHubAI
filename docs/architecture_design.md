# KnowledgeHubAI 系统架构设计

## 🏗️ 整体架构图

```mermaid
graph TD
    A[用户请求] --> B[FastAPI入口]
    B --> C[LangGraph工作流引擎]
    
    subgraph "Agent架构层"
        C --> D[模型问题路由节点]
        D --> F[检索节点]
    end
    
    subgraph "RAG架构层"
        F --> I[LlamaIndex节点]
        I --> J[ChromaDB/PGVector]
        I --> K[Elasticsearch]
        K --> G[相关性过滤节点]
        J --> L[Rerank模型]
        L --> G[相关性过滤节点]
    end
    
    subgraph "基础设施层"
        G --> M[Qwen模型服务]
        M --> O[答案生成节点]
        O --> P[结果返回]
    end
    
    subgraph "监控层"
        C --> Q[Phoenix监控]
        Q --> R[性能指标收集]
    end
```

## RAG架构详解

```mermaid
graph TB
    A[用户查询] --> B{并行检索}
    B --> C[ES混合检索]
    B --> D[Embedding向量检索]

    E --> H[相关性过滤]
    G --> H
    H --> I[召回结果返回]
    
    subgraph "检索优化"
        C --> J[关键词匹配]
        C --> K[语义相似度]
        K --> E[ES召回结果]
        J --> E[ES召回结果]
        D --> F[向量召回文档]
        F --> G[Rerank排序]
    end
```

## 📊 核心组件说明

### Agent架构组件
- **Skill Manager**: 动态技能管理，支持skill.md配置
- **Prompt Manager**: 动态Prompt加载和切换机制

### RAG架构组件
- **问题分类节点**: 自动识别问题复杂度
- **文档解析节点**: 支持多格式文档处理
- **检索节点**: 向量相似度检索
- **相关性过滤节点**: 多维度内容质量控制

### 基础设施组件
- **双模型路由**: Qwen-Flash(快) vs Qwen-Max(准)
- **多向量库**: ChromaDB和PGVector可切换
- **结构化存储**: Elasticsearch 8.0存储FAQ
- **监控集成**: Phoenix实时性能追踪

## 🏗️ 技术架构详解

### 1. 系统架构设计

KnowledgeHubAI采用分层架构设计，分为以下几个核心层次：

**应用层（Application Layer）**
- FastAPI RESTful API接口
- WebSocket实时通信
- 文件上传和下载服务

**编排层（Orchestration Layer）**
- LangGraph工作流引擎
- Agent智能代理系统
- 状态管理和持久化

**处理层（Processing Layer）**
- 文档解析和预处理
- 向量嵌入和检索
- 答案生成和优化

**存储层（Storage Layer）**
- 向量数据库（ChromaDB/PGVector）
- 结构化存储（Elasticsearch）
- 关系数据库（PostgreSQL）

**基础设施层（Infrastructure Layer）**
- 模型服务（Qwen系列）
- 监控和日志
- 容器化部署

### 2. 模块划分

```
src/knowledge_hub_ai/
├── api/                 # API接口层
│   ├── routers/         # 路由定义
│   └── models/          # 数据模型
├── core/                # 核心引擎
│   ├── workflow.py      # LangGraph工作流
│   ├── agent.py         # Agent代理
│   └── state.py         # 状态管理
├── providers/           # 抽象提供者
│   ├── llm/             # 大语言模型
│   ├── embedding/       # 嵌入模型
│   ├── vector_store/    # 向量存储
│   └── rerank/          # 重排序模型
├── nodes/               # 工作流节点
│   ├── classifier.py    # 问题分类
│   ├── parser.py        # 文档解析
│   ├── retriever.py     # 文档检索
│   ├── filter.py        # 相关性过滤
│   └── generator.py     # 答案生成
├── services/            # 业务服务
│   ├── document.py      # 文档服务
│   ├── qa.py            # 问答服务
│   └── storage.py       # 存储服务
├── utils/               # 工具模块
│   ├── parsers/         # 文档解析器
│   └── helpers/         # 辅助函数
├── config/              # 配置管理
└── monitoring/          # 监控集成
```

### 3. Agent及数据清洗流程说明

```mermaid
graph TD
    subgraph "Agent"
        A[用户提问] --> B[问题分类]
        B --> C{问题复杂度}
        C -->|简单问题| D[Qwen-Flash处理]
        C -->|复杂问题| E[Qwen-Max处理]
        D --> F[向量检索]
        E --> F
        F --> G[文档召回]
        G --> H[相关性过滤]
        H --> J[答案生成]
        J --> L[结果返回]
    end
    subgraph "后台处理"
        M[文档上传] --> N[文档解析]
        N --> O{是否为FAQ}
        O -->|是| P[FAQ提取]
        O -->|否| Q[向量化处理]
        P --> R[存储到ES]
        Q --> S[存储到向量库]
    end
```

**详细流程**：

1. **问题接收**：API接收用户问题和相关参数
2. **并行检索**：同时进行ES混合检索和Emb向量检索
3. **ES混合检索**：结合向量相似度和关键词匹配
4. **Emb向量检索**：基于语义相似度召回相关文档
5. **重排序优化**：使用Rerank模型对向量检索结果进行排序
6. **结果合并**：将ES结果和排序后的向量结果合并
7. **相关性过滤**：多维度评估召回内容相关性
8. **结果返回**：提供召回的文档列表和相关性评分

**后台处理流程**：

1. **文档上传**：接收各种格式的文档文件
2. **文档解析**：根据文件类型选择合适的解析器
3. **智能路由**：判断是否为FAQ文档
4. **FAQ处理**：直接提取关键信息存储到Elasticsearch
5. **向量化处理**：对普通文档进行Embedding处理
6. **存储管理**：分别存储到向量库和结构化存储