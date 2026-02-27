# KnowledgeHubAI 部署指南

## 🚀 部署方式

### 完整部署流程

#### 第一步：克隆项目
```bash
# 克隆项目到本地
git clone https://github.com/lemon890918-png/KnowledgeHubAI.git
cd KnowledgeHubAI

# 查看项目结构
ls -la
```

#### 第二步：环境准备
```bash
# 检查系统环境
python --version  # 应显示 Python 3.12+
docker --version  # 应显示 Docker 20.10+
docker compose version  # 应显示 Docker Compose v2.0+

# 检查Docker服务状态
sudo systemctl status docker  # Linux
docker info  # macOS/Windows
```

#### 第三步：配置环境变量
```bash
# 复制环境配置模板
cp config/.env.example config/.env

# 编辑配置文件（关键配置项）
nano config/.env

# 配置的AI模型API密钥（如果不配置，默认使用mockLLM）
DASHSCOPE_API_KEY=sk-your-qwen-api-key-here    # 阿里云Qwen模型
OPENAI_API_KEY=sk-your-openai-api-key-here     # OpenAI模型
GOOGLE_API_KEY=your-google-api-key-here        # Google Gemini模型
ANTHROPIC_API_KEY=your-anthropic-api-key-here  # Anthropic Claude模型

# 数据库配置
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=knowledge_hub
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres_password

# Elasticsearch配置
ELASTICSEARCH_HOST=http://elasticsearch:9200
ELASTICSEARCH_USER=elastic
ELASTICSEARCH_PASSWORD=elastic_password

# 可选配置（使用默认值即可）
VECTOR_STORE_PROVIDER=chroma  # 或 pgvector
LOG_LEVEL=INFO
```

**重要提示**：
- 至少配置一个AI模型的API密钥才能使用问答功能
- 如果不配置API密钥，系统将使用Mock模式（仅用于测试）
- 获取API密钥的官方渠道：
  - Qwen: 阿里云DashScope控制台
  - OpenAI: OpenAI平台
  - Gemini: Google AI Studio
  - Claude: Anthropic控制台

#### 第四步：构建和部署
```bash
# 进入Docker目录
cd docker

# 构建Docker镜像（首次约10-15分钟）
docker compose build --no-cache

# 启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps

# 查看服务日志
docker compose logs -f
```

#### 第五步：验证部署
```bash
# 等待服务完全启动（约2-3分钟）
sleep 180

# 检查各服务状态
# 1. API服务
curl -s http://localhost:8000/ | jq '.'

# 2. 健康检查
curl -s http://localhost:8000/health | jq '.'

# 3. 可用提供者
curl -s http://localhost:8000/providers | jq '.'

# 4. Docker容器状态
docker compose ps
```

## 🧪 功能测试

### 文档上传测试
```bash
# 创建测试文档
cat > test_document.txt << EOF
这是一个测试文档。

系统说明部分：
README中需要说明的内容包括系统架构设计、部署指南、API接口文档、配置说明和使用教程。

核心功能：
系统提供了文档上传和处理、智能问答、知识检索、向量存储等功能。

技术栈：
主要技术包括Python 3.12、LangGraph、LlamaIndex、FastAPI、Docker等。
EOF

# 上传文档到知识库
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "files=@test_document.txt" \
  -F "collection_name=test_collection"

# 上传多个文档示例
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "files=@doc1.txt" \
  -F "files=@doc2.md" \
  -F "collection_name=my_collection" \
  -F "is_faq=false"
```

### 智能问答测试
```bash
# 基础问答
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "README中需要说明什么内容？",
    "collection_name": "test_collection"
  }'

# 带会话ID的问答
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "系统的核心功能有哪些？",
    "collection_name": "test_collection",
    "session_id": "session_123"
  }'

# 查询特定文档集合
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "使用的技术栈是什么？",
    "collection_name": "my_collection"
  }'
```

### 系统健康检查
```bash
# 健康状态检查
curl -X GET "http://localhost:8000/api/v1/health"

# API文档访问
# 浏览器打开: http://localhost:8000/docs
# OpenAPI规范: http://localhost:8000/openapi.json
```

## ⚙️ 常用管理命令

```bash
# 查看服务日志
docker compose logs -f api
docker compose logs -f postgres
docker compose logs -f elasticsearch

# 重启特定服务
docker compose restart api
docker compose restart postgres

# 停止所有服务
docker compose down

# 停止并清理数据卷
docker compose down -v

# 重新构建
docker compose build --no-cache
docker compose up -d

# 查看资源使用
docker stats
```

## 🔧 故障排除

### 常见问题及解决方案

1. **端口占用问题**
```bash
# 检查端口占用
lsof -i :8000
lsof -i :5432
lsof -i :9200

# 杀掉占用进程
kill -9 <PID>
```

2. **Docker权限问题**
```bash
# Linux系统添加用户到docker组
sudo usermod -aG docker $USER
newgrp docker
```

3. **内存不足**
```bash
# 调整Docker资源限制
# 在Docker Desktop中设置至少8GB内存
```

4. **服务启动失败**
```bash
# 查看详细错误日志
docker compose logs --tail=100

# 检查容器状态
docker compose ps -a

# 重新启动失败的服务
docker compose up -d --force-recreate
```

5. **网络连接问题**
```bash
# 检查容器间网络连通性
docker compose exec api ping postgres
docker compose exec api ping elasticsearch
```

## API使用示例

### 文档上传接口
```bash
# 单文件上传
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "files=@document.txt" \
  -F "collection_name=my_collection"

# 多文件上传
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "files=@doc1.txt" \
  -F "files=@doc2.md" \
  -F "files=@doc3.pdf" \
  -F "collection_name=document_library" \
  -F "is_faq=false"

# FAQ文档上传
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "files=@faq_document.txt" \
  -F "collection_name=faq_collection" \
  -F "is_faq=true"
```

### 智能问答接口
```bash
# 基础问答
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "系统的主要功能是什么？",
    "collection_name": "default"
  }'

# 带会话上下文的问答
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "能详细介绍一下技术架构吗？",
    "collection_name": "technical_docs",
    "session_id": "user_session_456"
  }'

# 复杂问题查询
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "README文档中提到的部署步骤有哪些？",
    "collection_name": "documentation"
  }'
```

### 系统管理接口
```bash
# 健康检查
curl -X GET "http://localhost:8000/api/v1/health"

# 获取可用模型提供者
curl -X GET "http://localhost:8000/api/v1/providers"

# 查看文档集合列表
curl -X GET "http://localhost:8000/api/v1/collections"
```

### 响应示例

**文档上传成功响应：**
```json
{
  "success": true,
  "processed_documents": 1,
  "document_chunks": 3,
  "collection_name": "test_collection",
  "is_faq": false,
  "storage_location": "vector_store",
  "error": null
}
```

**问答接口响应：**
```json
{
  "answer": "README中需要说明系统架构设计、部署指南、API接口文档、配置说明和使用教程等内容。",
  "sources": [
    {
      "document_id": "doc_abc123",
      "chunk_id": "doc_abc123_chunk_0",
      "content_preview": "README中需要说明的内容包括系统架构设计、部署指南、API接口文档...",
      "highlighted_content": "README中需要说明的内容包括系统架构设计、部署指南、API接口文档...",
      "relevance_score": 0.95,
      "rank": 1,
      "highlight_positions": [[0, 6], [15, 21]]
    }
  ],
  "confidence": 0.9,
  "usage": {
    "prompt_tokens": 85,
    "completion_tokens": 42,
    "total_tokens": 127
  },
  "execution_time": {
    "total": 2.3
  },
  "error": null
}
```