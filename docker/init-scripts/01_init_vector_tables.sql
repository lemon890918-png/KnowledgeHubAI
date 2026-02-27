-- 初始化向量存储表结构
-- 在PostgreSQL启动时自动执行

-- 创建向量扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 创建文档向量存储表
CREATE TABLE IF NOT EXISTS document_embeddings (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(384),  -- 默认维度，可在应用中动态调整
    metadata JSONB,
    collection TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_document_embeddings_collection ON document_embeddings(collection);
CREATE INDEX IF NOT EXISTS idx_document_embeddings_embedding ON document_embeddings 
    USING ivfflat (embedding vector_cosine_ops);

-- 创建短期记忆存储表（用于LangGraph checkpoint）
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
CREATE INDEX IF NOT EXISTS idx_conversation_checkpoints_thread ON conversation_checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS idx_conversation_checkpoints_created_at ON conversation_checkpoints(created_at DESC);

-- 创建向量维度更新函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为向量表添加自动更新时间戳触发器
DROP TRIGGER IF EXISTS update_document_embeddings_updated_at ON document_embeddings;
CREATE TRIGGER update_document_embeddings_updated_at 
    BEFORE UPDATE ON document_embeddings 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 插入初始数据示例（可选）
-- INSERT INTO document_embeddings (id, content, collection) 
-- VALUES ('sample_1', '这是一个示例文档内容', 'default');

-- 授权给postgres用户
GRANT ALL PRIVILEGES ON TABLE document_embeddings TO postgres;
GRANT ALL PRIVILEGES ON TABLE conversation_checkpoints TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA public TO postgres;

-- 刷新权限
SELECT 'Vector tables initialized successfully' as status;