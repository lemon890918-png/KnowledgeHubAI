# KnowledgeHubAI 配置说明文档

## 📋 配置概述

KnowledgeHubAI采用分层配置管理，支持环境变量、配置文件和运行时配置三种方式，确保系统的灵活性和可维护性。

## 📁 配置文件结构

```
config/
├── config.yaml          # 主配置文件
├── .env.example         # 环境变量模板
└── models.yaml          # 模型配置文件
```

## ⚙️ 主配置文件 (config.yaml)

### 应用配置
```yaml
app:
  name: "KnowledgeHubAI"
  version: "1.0.0"
  environment: "production"  # development/staging/production
  debug: false
  log_level: "INFO"          # DEBUG/INFO/WARNING/ERROR
```

### API配置
```yaml
api:
  host: "0.0.0.0"
  port: 8000
  workers: 4
  timeout: 300               # 请求超时时间(秒)
  max_upload_size: "50MB"    # 最大上传文件大小
  cors_origins:
    - "http://localhost:3000"
    - "https://your-domain.com"
```

### 数据库配置
```yaml
database:
  postgresql:
    host: "${POSTGRES_HOST:localhost}"
    port: 5432
    database: "knowledge_hub"
    username: "${POSTGRES_USER:postgres}"
    password: "${POSTGRES_PASSWORD:postgres}"
    pool_size: 20
    max_overflow: 10
    
  redis:
    host: "${REDIS_HOST:localhost}"
    port: 6379
    db: 0
    password: "${REDIS_PASSWORD:}"
```

### 向量存储配置
```yaml
vector_store:
  provider: "pgvector"       # pgvector/chroma
  pgvector:
    table_name: "document_embeddings"
    distance_strategy: "cosine"  # cosine/euclidean/dot_product
    
  chroma:
    persist_directory: "./data/chroma"
    collection_name: "knowledge_base"
    distance_strategy: "cosine"
```

### 模型配置
```yaml
models:
  # LLM配置
  llm:
    provider: "qwen"         # qwen/mock
    qwen:
      api_key: "${QWEN_API_KEY}"
      base_url: "https://dashscope.aliyuncs.com/api/v1"
      default_model: "qwen-plus"
      flash_model: "qwen-turbo"    # 简单问题使用
      max_model: "qwen-max"        # 复杂问题使用
      temperature: 0.7
      max_tokens: 2048
      
    mock:
      response_delay: 0.1      # 模拟延迟(秒)
      error_rate: 0.0          # 错误率(0-1)
      
  # Embedding配置
  embedding:
    provider: "sentence_transformers"  # sentence_transformers/openai
    dimension: 384
    sentence_transformers:
      model_name: "sentence-transformers/all-MiniLM-L6-v2"
      device: "cpu"            # cpu/cuda
      normalize: true
      batch_size: 32
      
    openai:
      api_key: "${OPENAI_API_KEY}"
      model_name: "text-embedding-ada-002"
      
  # Rerank配置
  rerank:
    provider: "cohere"       # cohere/sentence_transformers
    top_k: 10
    threshold: 0.3           # 相关性阈值
    
    cohere:
      api_key: "${COHERE_API_KEY}"
      model_name: "rerank-multilingual-v2.0"
      
    sentence_transformers:
      model_name: "cross-encoder/ms-marco-MiniLM-L-6-v2"
```

### 文档处理配置
```yaml
document_processing:
  chunk_size: 500            # 文档切分大小
  chunk_overlap: 50          # 重叠字符数
  max_file_size: "100MB"     # 最大文件大小
  
  # 支持的文件类型
  supported_formats:
    - ".pdf"
    - ".docx"
    - ".pptx"
    - ".xlsx"
    - ".txt"
    
  # PDF处理配置
  pdf:
    extract_images: false
    ocr_enabled: true
    ocr_language: "chi_sim+eng"
    
  # Word处理配置
  word:
    extract_tables: true
    preserve_formatting: true
```

### QA流程配置
```yaml
qa_pipeline:
  # 检索配置
  retrieval:
    top_k: 5
    similarity_threshold: 0.3
    hybrid_search: true      # 是否启用混合搜索
    
  # 过滤配置
  filtering:
    relevance_threshold: 0.4  # 相关性过滤阈值
    max_documents: 10         # 最大文档数量
    
  # 答案生成配置
  generation:
    max_context_length: 3000
    system_prompt: "你是一个专业的知识助手..."
    enable_citations: true    # 是否启用引用标注
```

### 监控配置
```yaml
monitoring:
  # Phoenix监控
  phoenix:
    enabled: true
    project_name: "knowledge-hub-ai"
    endpoint: "http://localhost:6006"
    
  # Prometheus指标
  prometheus:
    enabled: true
    port: 9090
    
  # 日志配置
  logging:
    level: "INFO"
    format: "json"           # json/text
    rotation: "daily"        # daily/weekly/monthly
    retention_days: 30
```

### 存储配置
```yaml
storage:
  # 上传文件存储
  uploads:
    directory: "./data/uploads"
    max_age_days: 30
    cleanup_enabled: true
    
  # 缓存配置
  cache:
    ttl: 3600              # 缓存过期时间(秒)
    max_size: 10000        # 最大缓存项数
```

## 🔐 环境变量配置 (.env)

### 基础环境变量
```bash
# 应用环境
APP_ENV=production
APP_DEBUG=false
LOG_LEVEL=INFO

# 服务配置
API_HOST=0.0.0.0
API_PORT=8000

# 数据库连接
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=knowledge_hub
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# 缓存配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# Elasticsearch配置
ELASTICSEARCH_HOST=localhost
ELASTICSEARCH_PORT=9200
ELASTICSEARCH_USERNAME=
ELASTRICSEARCH_PASSWORD=
```

### 模型API密钥
```bash
# 阿里云Qwen
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# OpenAI
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# Cohere
COHERE_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxx

# Hugging Face (可选)
HUGGINGFACE_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxx
```

### 安全配置
```bash
# API认证
API_KEY_REQUIRED=true
MASTER_API_KEY=sk-master-xxxxxxxxxxxxxxxx
VALID_API_KEYS=key1,key2,key3

# CORS配置
ALLOWED_ORIGINS=http://localhost:3000,https://your-domain.com

# 加密密钥
ENCRYPTION_KEY=your-32-byte-encryption-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here
```

## 🎯 模型配置文件 (models.yaml)

### LLM模型配置
```yaml
llm_models:
  qwen:
    turbo:
      name: "qwen-turbo"
      description: "轻量级模型，适合简单问题"
      max_tokens: 2048
      price_per_1k_tokens:
        input: 0.0008
        output: 0.0024
        
    plus:
      name: "qwen-plus"
      description: "平衡型模型，通用场景"
      max_tokens: 8192
      price_per_1k_tokens:
        input: 0.002
        output: 0.006
        
    max:
      name: "qwen-max"
      description: "高性能模型，复杂推理"
      max_tokens: 32768
      price_per_1k_tokens:
        input: 0.020
        output: 0.060
```

### Embedding模型配置
```yaml
embedding_models:
  sentence_transformers:
    all-MiniLM-L6-v2:
      dimension: 384
      max_sequence_length: 512
      languages: ["en"]
      
    paraphrase-multilingual-MiniLM-L12-v2:
      dimension: 384
      max_sequence_length: 512
      languages: ["en", "zh", "ja", "ko", "de", "fr", "es"]
      
  openai:
    text-embedding-ada-002:
      dimension: 1536
      max_sequence_length: 8191
      price_per_1k_tokens: 0.0001
```

## 🔄 配置优先级

系统配置遵循以下优先级（从高到低）：

1. **环境变量** - 最高优先级
2. **配置文件** - 默认配置
3. **硬编码默认值** - 最低优先级

## 🛠️ 配置管理工具

### 配置验证脚本
```bash
# 验证配置文件语法
python scripts/validate_config.py

# 检查必需配置项
python scripts/check_required_config.py

# 生成配置报告
python scripts/generate_config_report.py
```

### 动态配置更新
```python
from src.knowledge_hub_ai.config.settings import get_settings

# 运行时修改配置
settings = get_settings()
settings.api.port = 8080
settings.models.llm.qwen.temperature = 0.5
```

## 🔧 配置最佳实践

### 1. 环境分离
```yaml
# 开发环境
app:
  environment: "development"
  debug: true
  log_level: "DEBUG"

# 生产环境
app:
  environment: "production"
  debug: false
  log_level: "WARNING"
```

### 2. 密钥安全管理
```bash
# 使用密钥管理服务
export QWEN_API_KEY=$(vault read secret/qwen/api_key)

# 或使用加密配置文件
ansible-vault encrypt config/secrets.yaml
```

### 3. 配置热更新
```python
# 监听配置文件变化
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class ConfigReloadHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.src_path.endswith('config.yaml'):
            reload_configuration()
```

## 📊 配置监控

### 配置变更追踪
```python
import hashlib

def get_config_hash():
    """获取配置文件哈希值"""
    with open('config/config.yaml', 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

# 定期检查配置变更
current_hash = get_config_hash()
if current_hash != last_hash:
    logger.info("Configuration changed, reloading...")
    reload_config()
```

### 配置健康检查
```bash
# 检查配置完整性
./scripts/config-health-check.sh

# 验证外部服务连接
./scripts/service-connectivity-test.sh
```

## 🆘 故障排除

### 常见配置问题

**问题1: 数据库连接失败**
```bash
# 检查配置
echo $POSTGRES_HOST
echo $POSTGRES_PASSWORD

# 测试连接
psql -h $POSTGRES_HOST -U $POSTGRES_USER -d $POSTGRES_DB
```

**问题2: 模型API调用失败**
```bash
# 验证API密钥
curl -H "Authorization: Bearer $QWEN_API_KEY" \
     https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation

# 检查配额
curl -H "Authorization: Bearer $QWEN_API_KEY" \
     https://dashscope.aliyuncs.com/api/v1/users/me/usage
```

**问题3: 向量存储初始化失败**
```bash
# 检查pgvector扩展
psql -c "SELECT * FROM pg_extension WHERE extname = 'vector';"

# 重新安装扩展（使用新的初始化脚本）
docker exec -it knowledgehubai-postgres-1 psql -U postgres -d knowledge_hub -f /docker-entrypoint-initdb.d/01_init_vector_tables.sql
```

---

**配置文档版本**: 1.0.0
**最后更新**: 2024-01-20