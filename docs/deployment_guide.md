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

# 必须配置的API密钥
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 可选配置（使用默认值即可）
VECTOR_STORE_PROVIDER=chroma  # 或 pgvector
ELASTICSEARCH_HOST=http://elasticsearch:9200
LOG_LEVEL=INFO
```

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
公司年假制度规定：
1. 工作满1年不满10年的员工，年休假5天
2. 工作满10年不满20年的员工，年休假10天  
3. 工作满20年的员工，年休假15天
EOF

# 上传文档
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "files=@test_document.txt" \
  -F "collection_name=test_collection" \
  -F "is_faq=false"
```

### 智能问答测试
```bash
# 基础问答
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "年假有多少天？",
    "collection_name": "test_collection"
  }' | jq '.'

# 带Metadata过滤的问答
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "年假制度是什么？",
    "collection_name": "test_collection",
    "metadata_filter": {
      "department": "HR"
    }
  }' | jq '.'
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

### 文档上传
```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "files=@document.pdf" \
  -F "collection_name=test_collection" \
  -F "is_faq=false"
```

### 智能问答
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "公司年假制度是什么？", "collection_name": "test_collection"}'
```

### 带Metadata过滤的问答
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "年假制度是什么？",
    "collection_name": "test_collection",
    "metadata_filter": {
      "department": "HR",
      "document_type": "policy"
    }
  }'
```