FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 安装基础系统依赖
RUN apt-get update && apt-get install -y \
    wget \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
COPY requirements-dev.txt .

# 设置pip超时和重试配置
ENV PIP_DEFAULT_TIMEOUT=1000 \
    PIP_RETRIES=5 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装Python依赖
RUN pip install --no-cache-dir --timeout 1000 --retries 5 -r requirements.txt python-multipart

# 复制应用代码
COPY src/ ./src/
COPY config/ ./config/

# 创建必要的目录
RUN mkdir -p ./data/uploads ./data/vectors ./data/documents ./data/chroma ./logs ./models ./.cache/huggingface

# 创建非root用户
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN chown -R appuser:appuser /app

# 创建并设置模型缓存目录权限
RUN mkdir -p /home/appuser/.cache/huggingface
RUN chown -R appuser:appuser /home/appuser/.cache

USER appuser

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:8000/api/v1/health >/dev/null 2>&1 || exit 1

# 启动命令
CMD ["python", "-m", "src.knowledge_hub_ai.api.app"]