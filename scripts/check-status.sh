#!/bin/bash
# KnowledgeHubAI 服务状态检查脚本

echo "📊 KnowledgeHubAI 服务状态检查"
echo "================================"

# 检查Phoenix服务
echo "🔍 Phoenix监控服务:"
if /Users/lemon/PycharmProjects/KnowledgeHubAI/scripts/phoenix-manager.sh status >/dev/null 2>&1; then
    /Users/lemon/PycharmProjects/KnowledgeHubAI/scripts/phoenix-manager.sh status
else
    echo "❌ Phoenix服务未运行或管理脚本不可用"
fi

echo ""

# 检查Docker服务
echo "🐳 Docker服务:"
cd /Users/lemon/PycharmProjects/KnowledgeHubAI/docker
if [ -f "docker-compose-minimal.yml" ]; then
    docker-compose -f docker-compose-minimal.yml ps
else
    echo "❌ 未找到docker-compose配置文件"
fi

echo ""

# 检查端口占用
echo "🔌 端口状态:"
echo "  6006 (Phoenix): $(lsof -i :6006 >/dev/null && echo "✅ 占用" || echo "❌ 空闲")"
echo "  8000 (API): $(lsof -i :8000 >/dev/null && echo "✅ 占用" || echo "❌ 空闲")"
echo "  5432 (PostgreSQL): $(lsof -i :5432 >/dev/null && echo "✅ 占用" || echo "❌ 空闲")"

echo ""

# 检查进程
echo "🔄 运行中的相关进程:"
ps aux | grep -E "(phoenix|knowledgehub|docker)" | grep -v grep

echo ""
echo "💡 使用提示:"
echo "  - 启动所有服务: ./scripts/start-services.sh"
echo "  - 停止所有服务: ./scripts/start-services.sh stop"
echo "  - 管理Phoenix: ./scripts/phoenix-manager.sh {start|stop|status|logs}"