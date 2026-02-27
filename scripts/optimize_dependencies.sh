#!/bin/bash
# 精简依赖安装和构建脚本

echo "=== 开始精简依赖优化 ==="

# 备份原始requirements.txt
cp requirements.txt requirements.txt.backup

# 使用精简版本
cp requirements.slim.txt requirements.txt

echo "✓ 已切换到精简依赖配置"

# 清理之前的构建缓存
echo "清理Docker构建缓存..."
docker builder prune -f

# 构建精简版镜像
echo "开始构建精简版Docker镜像..."
docker build -f docker/Dockerfile -t knowledge-hub-ai-slim .

if [ $? -eq 0 ]; then
    echo "✓ 精简版镜像构建成功"
    echo "✓ 镜像大小对比:"
    echo "  原始镜像: $(docker images knowledge-hub-ai:latest --format '{{.Size}}' 2>/dev/null || echo 'N/A')"
    echo "  精简镜像: $(docker images knowledge-hub-ai-slim --format '{{.Size}}')"
else
    echo "✗ 精简版镜像构建失败"
    # 恢复备份
    cp requirements.txt.backup requirements.txt
    exit 1
fi

# 运行基本功能测试
echo "运行基本功能测试..."
docker run --rm knowledge-hub-ai-slim python -c "
import sys
print('Python版本:', sys.version)
try:
    import langgraph
    print('✓ langgraph 导入成功')
except ImportError as e:
    print('✗ langgraph 导入失败:', e)

try:
    import llama_index
    print('✓ llama_index 导入成功')
except ImportError as e:
    print('✗ llama_index 导入失败:', e)

try:
    import fastapi
    print('✓ fastapi 导入成功')
except ImportError as e:
    print('✗ fastapi 导入失败:', e)

try:
    import chromadb
    print('✓ chromadb 导入成功')
except ImportError as e:
    print('✗ chromadb 导入失败:', e)

try:
    import sentence_transformers
    print('✓ sentence_transformers 导入成功')
except ImportError as e:
    print('✗ sentence_transformers 导入失败:', e)
"

echo "=== 精简优化完成 ==="
echo "如需恢复原始配置: cp requirements.txt.backup requirements.txt"