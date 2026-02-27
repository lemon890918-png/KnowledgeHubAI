#!/bin/bash

# Docker部署和API验证脚本
# 包含完整的部署、启动和curl测试流程

set -e

echo "🚀 开始Docker部署和API验证..."

# 1. 清理旧的容器和镜像
echo "🧹 清理旧的容器和镜像..."
docker-compose -f docker/docker-compose.yml down -v 2>/dev/null || true
docker rmi knowledgehubai_api:latest 2>/dev/null || true

# 2. 构建Docker镜像
echo "🏗️ 构建Docker镜像..."
cd docker && docker-compose build --no-cache

# 3. 启动服务
echo "🏃 启动所有服务..."
docker-compose up -d

# 4. 等待服务启动
echo "⏳ 等待服务启动..."
sleep 30

# 5. 检查服务状态
echo "🔍 检查服务状态..."
docker-compose ps

# 6. 检查API服务是否就绪
echo "🧪 测试API服务可用性..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health >/dev/null 2>&1; then
        echo "✅ API服务已就绪"
        break
    fi
    echo "⏳ 等待API服务启动... ($i/30)"
    sleep 5
done

# 7. 创建测试文件
echo "📝 创建测试文档..."
cat > test_document.txt << EOF
公司年假制度规定：
1. 工作满1年不满10年的员工，年休假5天
2. 工作满10年不满20年的员工，年休假10天  
3. 工作满20年的员工，年休假15天
EOF

# 8. 测试文档上传API (带metadata)
echo "📤 测试文档上传API..."
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_document.txt" \
  -F "collection_name=test_collection" \
  -F "is_faq=false" \
  -F 'metadata={"department":"HR","document_type":"policy","version":"1.0"}'

echo -e "\n"

# 9. 测试FAQ文档上传
echo "📤 测试FAQ文档上传..."
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_document.txt" \
  -F "collection_name=faq_collection" \
  -F "is_faq=true" \
  -F 'metadata={"category":"leave_policy","priority":"high"}'

echo -e "\n"

# 10. 测试问答API (带metadata过滤)
echo "💬 测试问答API..."
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "年假有多少天？",
    "collection_name": "test_collection",
    "metadata_filter": {
      "department": "HR",
      "document_type": "policy"
    }
  }'

echo -e "\n"

# 11. 测试FAQ问答API
echo "💬 测试FAQ问答API..."
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "年假制度是什么？",
    "collection_name": "faq_collection",
    "metadata_filter": {
      "category": "leave_policy"
    }
  }'

echo -e "\n"

# 12. 查看服务日志
echo "📋 查看API服务日志..."
docker-compose logs api | tail -20

# 13. 清理测试文件
rm -f test_document.txt

echo "✅ Docker部署和API验证完成！"
echo "📊 可以通过以下命令查看更多信息："
echo "  - 查看所有服务状态: docker-compose -f docker/docker-compose.yml ps"
echo "  - 查看API日志: docker-compose -f docker/docker-compose.yml logs api"
echo "  - 停止服务: docker-compose -f docker/docker-compose.yml down"