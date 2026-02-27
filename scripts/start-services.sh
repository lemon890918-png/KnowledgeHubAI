#!/bin/bash
# KnowledgeHubAI 完整服务启动脚本

set -e

PROJECT_DIR="/Users/lemon/PycharmProjects/KnowledgeHubAI"
DOCKER_DIR="$PROJECT_DIR/docker"
PHOENIX_MANAGER="$PROJECT_DIR/scripts/phoenix-manager.sh"

# 检查是否为停止命令
if [ "$1" = "stop" ]; then
    echo "🛑 停止所有服务..."
    # 停止Docker服务
    if [ -f "$DOCKER_DIR/docker-compose-minimal.yml" ]; then
        docker-compose -f "$DOCKER_DIR/docker-compose-minimal.yml" down 2>/dev/null || true
    fi
    # 停止Phoenix服务
    "$PHOENIX_MANAGER" stop 2>/dev/null || true
    echo "✅ 所有服务已停止"
    exit 0
fi

# 信号处理函数
cleanup() {
    echo "\n🛑 正在停止所有服务..."
    # 停止Docker服务
    if [ -f "$DOCKER_DIR/docker-compose-minimal.yml" ]; then
        docker-compose -f "$DOCKER_DIR/docker-compose-minimal.yml" down 2>/dev/null || true
    fi
    # 停止Phoenix服务
    "$PHOENIX_MANAGER" stop 2>/dev/null || true
    exit 0
}

# 注册信号处理器
trap cleanup SIGINT SIGTERM

echo "🚀 启动 KnowledgeHubAI 完整服务套件..."

# 检查Docker是否运行
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker未运行，请先启动Docker Desktop"
    exit 1
fi

# 启动Phoenix监控服务
echo "📊 启动Phoenix监控服务..."
"$PHOENIX_MANAGER" start
if [ $? -eq 0 ]; then
    echo "✅ Phoenix监控服务启动成功"
else
    echo "❌ Phoenix监控服务启动失败"
    exit 1
fi

# 等待Phoenix完全启动
sleep 5

# 进入docker目录
cd "$DOCKER_DIR"

echo "📁 当前目录: $(pwd)"

# 检查配置文件
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ 找不到 docker-compose.yml 文件"
    exit 1
fi

echo "🔧 验证配置文件..."
docker-compose -f docker-compose.yml config >/dev/null
if [ $? -eq 0 ]; then
    echo "✅ 配置文件验证通过"
else
    echo "❌ 配置文件验证失败"
    exit 1
fi

# 构建并启动服务
echo "🏗️  构建并启动核心服务..."
docker-compose -f docker-compose-minimal.yml up -d --build

if [ $? -eq 0 ]; then
    echo "✅ 核心服务启动成功！"
    echo ""
    echo "📊 服务状态:"
    docker-compose -f docker-compose-minimal.yml ps
    echo ""
    echo "🔗 访问地址:"
    echo "  API服务: http://localhost:8000"
    echo "  API文档: http://localhost:8000/docs"
    echo "  Phoenix监控: http://localhost:6006"
    echo "  PostgreSQL: localhost:5432"
    echo ""
    echo "📋 服务管理命令:"
    echo "  停止所有服务: ./$0 stop"
    echo "  查看Docker日志: docker-compose -f docker-compose-minimal.yml logs -f"
    echo "  查看Phoenix日志: $PHOENIX_MANAGER logs"
    echo ""
    echo "💡 提示: 按 Ctrl+C 可以优雅停止所有服务"
    
    # 保持脚本运行，等待用户中断
    while true; do
        sleep 1
    done
    
else
    echo "❌ 核心服务启动失败"
    echo "查看详细错误信息:"
    docker-compose -f docker-compose-minimal.yml logs
    cleanup
    exit 1
fi