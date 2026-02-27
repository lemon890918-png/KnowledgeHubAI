# KnowledgeHubAI API 接口文档

## 📋 API概述

KnowledgeHubAI提供RESTful API接口，支持文档上传、智能问答、对话管理等功能。所有API均遵循JSON格式交互，支持身份验证和错误处理。

## 🔐 认证方式

### API密钥认证
```http
Authorization: Bearer YOUR_API_KEY
```

### 示例
```bash
curl -H "Authorization: Bearer sk-xxxxxxxxxxxx" \
     http://localhost:8000/api/v1/health
```

## 📡 基础信息

- **基础URL**: `http://localhost:8000/api/v1`
- **协议**: HTTP/HTTPS
- **数据格式**: JSON
- **字符编码**: UTF-8

## 📁 文档管理接口

### 上传文档

**POST** `/upload`

上传并处理文档，支持多种格式。

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| file | file | 是 | 文档文件 |
| collection | string | 否 | 集合名称，默认为"default" |
| chunk_size | integer | 否 | 文档切分大小，默认500 |
| overlap | integer | 否 | 重叠字符数，默认50 |

#### 请求示例
```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "file=@company_policy.pdf" \
  -F "collection=hr_documents" \
  -F "chunk_size=300"
```

#### 响应示例
```json
{
  "success": true,
  "document_id": "doc_1234567890",
  "filename": "company_policy.pdf",
  "chunks_processed": 15,
  "collection": "hr_documents",
  "processing_time": 2.34
}
```

### 删除文档

**DELETE** `/documents/{document_id}`

删除指定文档及其向量化数据。

#### 请求示例
```bash
curl -X DELETE "http://localhost:8000/api/v1/documents/doc_1234567890" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

#### 响应示例
```json
{
  "success": true,
  "document_id": "doc_1234567890",
  "deleted_chunks": 15
}
```

### 列出文档集合

**GET** `/collections`

获取所有文档集合信息。

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/collections" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

#### 响应示例
```json
{
  "collections": [
    {
      "name": "hr_documents",
      "document_count": 25,
      "chunk_count": 342,
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "name": "technical_docs",
      "document_count": 18,
      "chunk_count": 287,
      "created_at": "2024-01-10T14:22:00Z"
    }
  ]
}
```

## 💬 问答接口

### 智能问答

**POST** `/ask`

基于知识库进行智能问答。

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| question | string | 是 | 用户问题 |
| collection | string | 否 | 知识库集合，默认为"default" |
| stream | boolean | 否 | 是否启用流式响应，默认false |
| top_k | integer | 否 | 检索文档数量，默认5 |
| temperature | number | 否 | 模型温度，0-1之间，默认0.7 |

#### 请求示例
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "question": "公司的年假制度是什么？",
    "collection": "hr_documents",
    "stream": false,
    "top_k": 5
  }'
```

#### 响应示例（普通模式）
```json
{
  "answer": "根据公司政策，员工享有每年15天带薪年假，工作满一年后开始享受。",
  "confidence": 0.87,
  "sources": [
    {
      "document_id": "doc_1234567890",
      "content_preview": "员工福利政策规定，正式员工每年享有15天带薪年假...",
      "relevance_score": 0.92,
      "rank": 1
    }
  ],
  "processing_time": 1.23,
  "token_usage": {
    "prompt_tokens": 245,
    "completion_tokens": 87,
    "total_tokens": 332
  }
}
```

#### 流式响应示例
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{"question": "公司福利有哪些？", "stream": true}'
```

响应为SSE格式：
```
data: {"type": "chunk", "content": "根据"}
data: {"type": "chunk", "content": "公司政"}
data: {"type": "chunk", "content": "策，员"}
...
data: {"type": "complete", "sources": [...], "confidence": 0.87}
```

### 多轮对话

**POST** `/chat`

支持上下文的多轮对话。

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| session_id | string | 否 | 对话会话ID，为空则创建新会话 |
| messages | array | 是 | 对话消息历史 |
| collection | string | 否 | 知识库集合 |

#### 请求示例
```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "session_id": "sess_abcdef123456",
    "messages": [
      {"role": "user", "content": "你好"},
      {"role": "assistant", "content": "您好！有什么我可以帮您的吗？"},
      {"role": "user", "content": "我想了解一下公司的考勤制度"}
    ],
    "collection": "hr_documents"
  }'
```

#### 响应示例
```json
{
  "session_id": "sess_abcdef123456",
  "answer": "公司实行弹性工作制，核心工作时间为上午10点至下午4点，每天工作8小时。",
  "confidence": 0.91,
  "sources": [...],
  "processing_time": 0.87
}
```

## 📊 系统管理接口

### 健康检查

**GET** `/health`

检查系统各组件健康状态。

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/health"
```

#### 响应示例
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "components": {
    "database": "healthy",
    "vector_store": "healthy",
    "elasticsearch": "healthy",
    "llm_provider": "healthy"
  },
  "timestamp": "2024-01-20T15:30:45Z"
}
```

### 系统指标

**GET** `/metrics`

获取系统性能指标。

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/metrics"
```

#### 响应示例
```json
{
  "requests_total": 1250,
  "requests_per_second": 2.3,
  "average_response_time": 1.45,
  "error_rate": 0.02,
  "active_connections": 15,
  "memory_usage_mb": 512,
  "cpu_usage_percent": 23.5
}
```

### Token使用统计

**GET** `/stats/tokens`

获取Token使用和成本统计。

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| days | integer | 否 | 统计天数，默认7天 |

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/stats/tokens?days=30" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

#### 响应示例
```json
{
  "period_days": 30,
  "total_tokens": 125000,
  "estimated_cost": 12.50,
  "currency": "USD",
  "daily_usage": {
    "2024-01-20": {
      "prompt_tokens": 25000,
      "completion_tokens": 8000,
      "total_tokens": 33000
    }
  }
}
```

## 🔍 搜索接口

### 语义搜索

**POST** `/search`

基于语义相似度搜索文档内容。

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| query | string | 是 | 搜索查询 |
| collection | string | 否 | 搜索集合 |
| top_k | integer | 否 | 返回结果数量 |

#### 请求示例
```bash
curl -X POST "http://localhost:8000/api/v1/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "query": "员工培训计划",
    "collection": "hr_documents",
    "top_k": 10
  }'
```

#### 响应示例
```json
{
  "results": [
    {
      "id": "chunk_12345",
      "content": "新员工入职培训计划包括企业文化介绍、岗位技能培训等内容...",
      "document_id": "doc_67890",
      "similarity_score": 0.89,
      "metadata": {
        "filename": "training_manual.pdf",
        "page": 5
      }
    }
  ],
  "total_results": 15,
  "processing_time": 0.12
}
```

## ⚙️ 配置管理接口

### 获取配置信息

**GET** `/config`

获取当前系统配置信息。

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/config" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

#### 响应示例
```json
{
  "models": {
    "llm_provider": "qwen",
    "embedding_provider": "sentence_transformers",
    "rerank_provider": "cohere"
  },
  "vector_store": {
    "provider": "pgvector",
    "distance_strategy": "cosine"
  },
  "limits": {
    "max_upload_size": "50MB",
    "max_chunk_size": 1000
  }
}
```

## 📈 监控接口

### Phoenix追踪

**GET** `/traces`

获取最近的追踪记录（需要Phoenix启用）。

#### 请求示例
```bash
curl "http://localhost:8000/api/v1/traces?limit=50" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## ❌ 错误响应格式

所有错误响应遵循统一格式：

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "请求参数无效",
    "details": "缺少必需参数: question"
  }
}
```

### 常见错误码
- `INVALID_REQUEST`: 请求参数错误
- `UNAUTHORIZED`: 未授权访问
- `NOT_FOUND`: 资源不存在
- `INTERNAL_ERROR`: 内部服务器错误
- `RATE_LIMIT_EXCEEDED`: 请求频率超限

## 📦 SDK客户端示例

### Python客户端
```python
import requests

class KnowledgeHubClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def ask_question(self, question, collection="default"):
        response = requests.post(
            f"{self.base_url}/ask",
            headers=self.headers,
            json={
                "question": question,
                "collection": collection
            }
        )
        return response.json()

# 使用示例
client = KnowledgeHubClient("http://localhost:8000/api/v1", "YOUR_API_KEY")
result = client.ask_question("公司年假制度是什么？")
print(result["answer"])
```

### JavaScript客户端
```javascript
class KnowledgeHubClient {
    constructor(baseUrl, apiKey) {
        this.baseUrl = baseUrl;
        this.headers = {
            'Authorization': `Bearer ${apiKey}`,
            'Content-Type': 'application/json'
        };
    }
    
    async askQuestion(question, collection = 'default') {
        const response = await fetch(`${this.baseUrl}/ask`, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify({ question, collection })
        });
        return response.json();
    }
}

// 使用示例
const client = new KnowledgeHubClient('http://localhost:8000/api/v1', 'YOUR_API_KEY');
const result = await client.askQuestion('公司年假制度是什么？');
console.log(result.answer);
```

## 🔄 WebSocket支持

系统同时支持WebSocket实现实时通信：

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => {
    ws.send(JSON.stringify({
        type: 'ask',
        data: {
            question: '实时问答测试',
            collection: 'default'
        }
    }));
};

ws.onmessage = (event) => {
    const response = JSON.parse(event.data);
    console.log('收到回复:', response);
};
```

---

**API文档版本**: 1.0.0
**最后更新**: 2024-01-20