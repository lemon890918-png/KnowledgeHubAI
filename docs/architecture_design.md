# KnowledgeHubAI 系统架构设计

## 🏗️ 整体架构图

```mermaid
graph TD
    A[用户请求] --> B[FastAPI入口]
    B --> C[LangGraph工作流引擎]
    
    subgraph "Agent架构层"
        C --> D[问题分类节点]
        D --> E[文档解析节点]
        E --> F[检索节点]
        F --> G[相关性过滤节点]
        G --> H[答案生成节点]
    end
    
    subgraph "RAG架构层"
        F --> I[向量存储层]
        I --> J[ChromaDB/PGVector]
        G --> K[Elasticsearch]
        H --> L[Rerank模型]
    end
    
    subgraph "基础设施层"
        J --> M[Qwen模型服务]
        K --> M
        L --> M
        M --> N[Embedding服务]
    end
    
    subgraph "监控层"
        C --> O[Phoenix监控]
        O --> P[性能指标收集]
    end
```

## Agent架构详解

```mermaid
graph LR
    A[用户问题] --> B[ReAct Agent]
    B --> C[Skill Manager]
    C --> D[动态Prompt加载]
    D --> E[工具调用]
    E --> F[执行结果]
    F --> B
```

## RAG架构详解

```mermaid
graph TB
    A[用户查询] --> B[Query理解]
    B --> C[向量检索]
    C --> D[文档召回]
    D --> E[相关性过滤]
    E --> F[答案生成]
    F --> G[结果返回]
    
    subgraph "检索优化"
        C --> H[HyDE增强]
        D --> I[多样性检索]
        E --> J[相似度阈值]
    end
```

## 📊 核心组件说明

### Agent架构组件
- **ReAct Agent**: 基于推理-行动循环的智能代理
- **Skill Manager**: 动态技能管理，支持skill.md配置
- **Prompt Manager**: 动态Prompt加载和切换机制

### RAG架构组件
- **问题分类节点**: 自动识别问题复杂度
- **文档解析节点**: 支持多格式文档处理
- **检索节点**: 向量相似度检索(HyDE增强)
- **相关性过滤节点**: 多维度内容质量控制
- **答案生成节点**: 基于上下文的答案合成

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

### 3. RAG 流程说明

```mermaid
graph TD
    A[用户提问] --> B[问题分类]
    B --> C{问题复杂度}
    C -->|简单问题| D[Qwen-Flash处理]
    C -->|复杂问题| E[Qwen-Max处理]
    D --> F[向量检索]
    E --> F
    F --> G[相关性过滤]
    G --> H[重排序优化]
    H --> I[答案生成]
    I --> J[结果返回]
    
    subgraph "后台处理"
        K[文档上传] --> L[文档解析]
        L --> M[向量化]
        M --> N[存储到向量库]
        N --> O[FAQ提取]
        O --> P[存储到ES]
    end
```

**详细流程**：

1. **问题接收**：API接收用户问题和相关参数
2. **智能分类**：Agent分析问题复杂度，选择合适模型
3. **向量检索**：使用HyDE技术增强查询理解
4. **内容过滤**：多维度评估召回内容相关性
5. **重排序优化**：使用交叉编码器提升排序质量
6. **答案合成**：基于最优上下文生成精准答案
7. **结果返回**：提供答案、置信度和来源信息