#!/bin/bash
# KnowledgeHubAI 服务停止脚本

set -e

echo "🛑 停止KnowledgeHubAI服务..."

# 停止服务
echo "🐳 停止Docker服务..."
docker-compose -f docker/docker-compose.yml down

# 可选：清理数据卷
if [ "$1" = "--clean" ]; then
    echo "🧹 清理数据卷..."
    docker-compose -f docker/docker-compose.yml down -v
fi

echo "✅ 服务已停止"

# 显示剩余容器
echo "📦 当前运行的容器:"
docker ps | grep knowledge || echo "无相关容器运行"