#!/bin/bash
# KnowledgeHubAI 完整安装脚本
# 确保所有依赖和服务都能正确安装

set -e  # 遇到错误立即退出

echo "🚀 开始 KnowledgeHubAI 完整安装..."

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Python版本
check_python_version() {
    log_info "检查Python版本..."
    PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
    MAJOR_VERSION=$(echo "$PYTHON_VERSION" | cut -d'.' -f1)
    MINOR_VERSION=$(echo "$PYTHON_VERSION" | cut -d'.' -f2)
    
    if [[ $MAJOR_VERSION -lt 3 ]] || [[ $MAJOR_VERSION -eq 3 && $MINOR_VERSION -lt 12 ]]; then
        log_error "Python版本必须 >= 3.12，当前版本: $PYTHON_VERSION"
        exit 1
    fi
    
    log_success "Python版本检查通过: $PYTHON_VERSION"
}

# 检查Docker和Docker Compose
check_docker() {
    log_info "检查Docker环境..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    # 检查Docker服务是否运行
    if ! docker info &> /dev/null; then
        log_error "Docker服务未运行，请启动Docker服务"
        exit 1
    fi
    
    log_success "Docker环境检查通过"
}

# 安装Python依赖
install_python_dependencies() {
    log_info "安装Python依赖包..."
    
    # 升级pip
    python3 -m pip install --upgrade pip
    
    # 安装项目依赖
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        log_success "基础依赖安装完成"
    fi
    
    # 安装开发依赖
    if [ -f "requirements-dev.txt" ]; then
        pip install -r requirements-dev.txt
        log_success "开发依赖安装完成"
    fi
    
    # 安装项目本身
    pip install -e .
    log_success "项目安装完成"
}

# 准备Docker环境
prepare_docker_environment() {
    log_info "准备Docker环境..."
    
    # 创建必要的目录
    mkdir -p docker/data docker/logs docker/models docker/init-scripts
    
    # 检查初始化脚本（使用新的统一初始化脚本）
    if [ ! -f "docker/init-scripts/01_init_vector_tables.sql" ]; then
        log_info "创建统一的数据库初始化脚本..."
        mkdir -p docker/init-scripts
        cat > docker/init-scripts/01_init_vector_tables.sql << 'EOF'
-- 初始化向量存储表结构
-- 在PostgreSQL启动时自动执行

-- 创建向量扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 创建文档向量存储表
CREATE TABLE IF NOT EXISTS document_embeddings (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(384),
    metadata JSONB,
    collection TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建短期记忆存储表
CREATE TABLE IF NOT EXISTS conversation_checkpoints (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    parent_checkpoint_id TEXT,
    type TEXT NOT NULL,
    checkpoint JSONB NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_document_embeddings_collection ON document_embeddings(collection);
CREATE INDEX IF NOT EXISTS idx_document_embeddings_embedding ON document_embeddings 
    USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_conversation_checkpoints_thread ON conversation_checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS idx_conversation_checkpoints_created_at ON conversation_checkpoints(created_at DESC);

-- 创建更新时间戳函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 添加触发器
DROP TRIGGER IF EXISTS update_document_embeddings_updated_at ON document_embeddings;
CREATE TRIGGER update_document_embeddings_updated_at 
    BEFORE UPDATE ON document_embeddings 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 授权
GRANT ALL PRIVILEGES ON TABLE document_embeddings TO postgres;
GRANT ALL PRIVILEGES ON TABLE conversation_checkpoints TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA public TO postgres;

SELECT 'Vector tables initialized successfully' as status;
EOF
        log_success "数据库初始化脚本创建完成"
    fi
    
    # 检查配置文件
    if [ ! -f "config/.env" ]; then
        log_info "创建环境配置文件..."
        mkdir -p config
        cat > config/.env << 'EOF'
# 应用配置
APP_ENV=development
APP_DEBUG=true
LOG_LEVEL=INFO

# 数据库配置
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=knowledge_hub
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres_password

# Elasticsearch配置
ELASTICSEARCH_HOST=http://localhost:9200
ELASTICSEARCH_USER=elastic
ELASTICSEARCH_PASSWORD=elastic_password

# 模型API密钥（请替换为实际密钥）
QWEN_API_KEY=your_qwen_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
COHERE_API_KEY=your_cohere_api_key_here
EOF
        log_success "环境配置文件创建完成"
    fi
}

# 启动Docker服务
start_docker_services() {
    log_info "启动Docker服务..."
    
    cd docker
    
    # 拉取镜像
    log_info "拉取Docker镜像..."
    docker-compose pull
    
    # 启动服务
    log_info "启动服务容器..."
    docker-compose up -d
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 30
    
    # 检查服务状态
    log_info "检查服务状态..."
    docker-compose ps
    
    cd ..
}

# 验证安装
verify_installation() {
    log_info "验证安装..."
    
    # 检查Python模块导入
    log_info "检查Python模块..."
    python3 -c "
import sys
sys.path.insert(0, 'src')
try:
    from knowledge_hub_ai.config.settings import get_settings
    print('✅ 配置模块导入成功')
except Exception as e:
    print(f'❌ 配置模块导入失败: {e}')
    sys.exit(1)
"
    
    # 检查数据库连接
    log_info "检查数据库连接..."
    python3 -c "
import psycopg2
try:
    conn = psycopg2.connect(
        host='localhost',
        port=5432,
        database='knowledge_hub',
        user='postgres',
        password='postgres_password'
    )
    cursor = conn.cursor()
    cursor.execute('SELECT version();')
    version = cursor.fetchone()[0]
    print(f'✅ 数据库连接成功: {version[:50]}...')
    cursor.close()
    conn.close()
except Exception as e:
    print(f'❌ 数据库连接失败: {e}')
    sys.exit(1)
"
    
    # 检查Docker服务
    log_info "检查Docker服务..."
    if docker ps | grep -q "postgres"; then
        log_success "PostgreSQL服务运行正常"
    else
        log_error "PostgreSQL服务未运行"
    fi
    
    if docker ps | grep -q "elasticsearch"; then
        log_success "Elasticsearch服务运行正常"
    else
        log_error "Elasticsearch服务未运行"
    fi
    
    if docker ps | grep -q "redis"; then
        log_success "Redis服务运行正常"
    else
        log_error "Redis服务未运行"
    fi
}

# 运行测试
run_tests() {
    log_info "运行测试..."
    
    # 运行基础测试
    if [ -f "test_basic.py" ]; then
        python3 test_basic.py
    fi
    
    # 运行核心测试
    if [ -f "test_core.py" ]; then
        python3 test_core.py
    fi
}

# 主安装流程
main() {
    echo "========================================="
    echo "  KnowledgeHubAI 完整安装脚本"
    echo "========================================="
    echo
    
    # 执行安装步骤
    check_python_version
    check_docker
    install_python_dependencies
    prepare_docker_environment
    start_docker_services
    verify_installation
    run_tests
    
    echo
    echo "========================================="
    log_success "🎉 KnowledgeHubAI 安装完成!"
    echo "========================================="
    echo
    echo "下一步操作:"
    echo "1. 配置API密钥: 编辑 config/.env 文件"
    echo "2. 启动API服务: cd docker && docker-compose up -d"
    echo "3. 访问API文档: http://localhost:8000/docs"
    echo "4. 运行演示: python examples/demo.py"
    echo
}

# 运行主函数
main "$@"