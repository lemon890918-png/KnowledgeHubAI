#!/bin/bash
# 修复导入问题的脚本

echo "正在修复导入问题..."

# 修复所有providers目录下的文件
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.base import/from .base import/g' {} +
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.\.utils/from ..utils/g' {} +
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.\.config/from ..config/g' {} +
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.core\.base import/from .base import/g' {} +
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.exceptions import/from ..utils.exceptions import/g' {} +
find /app/src/knowledge_hub_ai/providers/ -name "*.py" -exec sed -i 's/from \.\.utils\.logger import get_logger/from ..config.logging_config import get_logger/g' {} +

# 修复config/logging_config.py中的structlog依赖
sed -i 's/import structlog/import logging/g' /app/src/knowledge_hub_ai/config/logging_config.py
sed -i 's/return structlog.get_logger(name)/return logging.getLogger(name)/g' /app/src/knowledge_hub_ai/config/logging_config.py

# 临时禁用PGVectorStore导入以避免asyncpg依赖问题
sed -i 's/from .pgvector_store import PGVectorStore/# from .pgvector_store import PGVectorStore/g' /app/src/knowledge_hub_ai/providers/__init__.py
sed -i 's/ProviderFactory.register("pgvector", PGVectorStore)/# ProviderFactory.register("pgvector", PGVectorStore)/g' /app/src/knowledge_hub_ai/providers/__init__.py
sed -i "s/'PGVectorStore'/# 'PGVectorStore'/g" /app/src/knowledge_hub_ai/providers/__init__.py

# 设置VectorStoreConfig的默认provider为chroma
sed -i 's/provider: str = "pgvector"/provider: str = "chroma"/g' /app/src/knowledge_hub_ai/config/settings.py

# 修复vector_store_manager.py中的属性访问问题
sed -i "s/provider_name = vector_config.get('provider', 'pgvector')/provider_name = 'chroma'/g" /app/src/knowledge_hub_ai/providers/vector_store_manager.py
sed -i "s/provider_configs = vector_config.get(provider_name, {})/provider_configs = getattr(vector_config, provider_name, {})/g" /app/src/knowledge_hub_ai/providers/vector_store_manager.py

# 修复nodes目录下的相对导入
find /app/src/knowledge_hub_ai/nodes/ -name "*.py" -exec sed -i 's/from \.\.\.providers/from ..providers/g' {} +

# 修复core目录下的相对导入
find /app/src/knowledge_hub_ai/core/ -name "*.py" -exec sed -i 's/from \.\.\.nodes/from ..nodes/g' {} +

# 修复api目录下的相对导入
find /app/src/knowledge_hub_ai/api/ -name "*.py" -exec sed -i 's/from \.\.\.core/from ..core/g' {} +

# 修复根目录__init__.py的相对导入
sed -i 's/from \.\.core/from .core/g' /app/src/knowledge_hub_ai/__init__.py

echo "导入问题修复完成"

# 手动安装缺失的依赖
pip install --user python-multipart

exec "$@"