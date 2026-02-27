#!/bin/bash

# KnowledgeHubAI 部署脚本

set -e

echo "🚀 开始部署 KnowledgeHubAI..."

# 检查Docker
if ! command -v docker &> /dev/null; then
    echo "❌ 请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 请先安装Docker Compose"
    exit 1
fi

# 创建必要的目录
echo "📁 创建数据目录..."
mkdir -p data/uploads data/vectors data/documents data/chroma logs models

# 复制环境配置文件
if [ ! -f config/.env ]; then
    echo "📋 复制环境配置文件..."
    cp config/.env.example config/.env
    echo "⚠️  请编辑 config/.env 文件，设置正确的API密钥和其他配置"
fi

# 构建镜像
echo "🏗️  构建Docker镜像..."
docker-compose build

# 启动服务
echo "🐳 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 30

# 检查服务状态
echo "🔍 检查服务状态..."
docker-compose ps

# 健康检查
echo "🏥 执行健康检查..."
if curl -f http://localhost:8000/api/v1/health; then
    echo "✅ 服务启动成功！"
    echo "🌐 API地址: http://localhost:8000"
    echo "📊 监控面板: http://localhost:6006"
    echo "🔍 Elasticsearch: http://localhost:9200"
    echo "📊 Kibana: http://localhost:5601"
else
    echo "❌ 服务启动失败，请检查日志:"
    echo "   docker-compose logs api"
fi

echo "🎉 部署完成！"