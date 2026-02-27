"""PGVector向量存储提供者实现"""

import asyncio
from typing import List, Optional, Dict, Any
import asyncpg
from pgvector.asyncpg import register_vector
import numpy as np
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from .base import BaseVectorStore, VectorDocument, SearchResult, ProviderConfig, ProviderType
from ..utils.exceptions import VectorStoreError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class PGVectorStore(BaseVectorStore):
    """PostgreSQL + pgvector向量存储提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.connection_pool = None
        self.table_name = config.config.get('table_name', 'document_embeddings')
        self.checkpoint_table = config.config.get('checkpoint_table', 'conversation_checkpoints')
        self.distance_strategy = config.config.get('distance_strategy', 'cosine')
        self.db_config = get_settings().database.postgresql
        self._engine = None
        self._async_engine = None
        
    async def initialize(self) -> None:
        """初始化PGVector连接"""
        try:
            # 构建连接字符串
            conn_str = (
                f"postgresql://{self.db_config['username']}:{self.db_config['password']}"
                f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
            )
            
            # 创建异步引擎
            self._async_engine = create_async_engine(
                conn_str,
                pool_size=self.db_config.get('pool_size', 20),
                max_overflow=self.db_config.get('max_overflow', 10),
                echo=False
            )
            
            # 初始化表结构
            await self._create_table()
            
            self._initialized = True
            logger.info("PGVector store initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize PGVector store: {e}")
            raise VectorStoreError(f"PGVector initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self._async_engine:
            await self._async_engine.dispose()
        self._async_engine = None
        self.connection_pool = None
        self._initialized = False
        logger.info("PGVector store cleaned up")
    
    def get_provider_info(self) -> Dict[str, Any]:
        """获取提供者信息"""
        return {
            "provider": "pgvector",
            "table_name": self.table_name,
            "distance_strategy": self.distance_strategy,
            "database": self.db_config.get('database')
        }
    
    async def _create_table(self) -> None:
        """创建向量表和checkpoint表"""
        # 文档向量表（保持原有逻辑）
        create_vector_table_sql = f"""
        CREATE EXTENSION IF NOT EXISTS vector;
        
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            embedding VECTOR({get_settings().models.embedding.dimension}),
            metadata JSONB,
            collection TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_{self.table_name}_collection ON {self.table_name}(collection);
        CREATE INDEX IF NOT EXISTS idx_{self.table_name}_embedding ON {self.table_name} 
            USING ivfflat (embedding vector_cosine_ops);
        """
        
        # Checkpoint表（用于短期记忆存储）
        create_checkpoint_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.checkpoint_table} (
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
        
        CREATE INDEX IF NOT EXISTS idx_{self.checkpoint_table}_thread ON {self.checkpoint_table}(thread_id);
        CREATE INDEX IF NOT EXISTS idx_{self.checkpoint_table}_created_at ON {self.checkpoint_table}(created_at DESC);
        """
        
        async with self._async_engine.begin() as conn:
            # 创建向量表
            await conn.execute(text(create_vector_table_sql))
            # 创建checkpoint表
            await conn.execute(text(create_checkpoint_table_sql))
        
        logger.info(f"Tables {self.table_name} and {self.checkpoint_table} created/verified")
    
    async def create_collection(self, collection_name: str, **kwargs) -> None:
        """创建集合（在PGVector中通过索引区分）"""
        # PGVector使用collection字段来区分不同的集合
        logger.info(f"Collection '{collection_name}' ready in PGVector")
    
    async def delete_collection(self, collection_name: str) -> None:
        """删除集合中的所有文档"""
        delete_sql = f"DELETE FROM {self.table_name} WHERE collection = :collection"
        
        async with self._async_engine.begin() as conn:
            await conn.execute(text(delete_sql), {"collection": collection_name})
        
        logger.info(f"Collection '{collection_name}' deleted from PGVector")
    
    async def add_documents(self,
                          documents: List[VectorDocument],
                          collection_name: str,
                          **kwargs) -> List[str]:
        """添加文档到向量存储"""
        if not self.is_initialized:
            await self.initialize()
        
        inserted_ids = []
        
        try:
            insert_sql = f"""
            INSERT INTO {self.table_name} (id, content, embedding, metadata, collection)
            VALUES (:id, :content, :embedding, :metadata, :collection)
            ON CONFLICT (id) DO UPDATE SET
                content = EXCLUDED.content,
                embedding = EXCLUDED.embedding,
                metadata = EXCLUDED.metadata,
                collection = EXCLUDED.collection,
                updated_at = CURRENT_TIMESTAMP
            """
            
            async with self._async_engine.begin() as conn:
                for doc in documents:
                    await conn.execute(text(insert_sql), {
                        "id": doc.id,
                        "content": doc.content,
                        "embedding": doc.embedding,
                        "metadata": doc.metadata,
                        "collection": collection_name
                    })
                    inserted_ids.append(doc.id)
            
            logger.debug(f"Added {len(inserted_ids)} documents to collection '{collection_name}'")
            return inserted_ids
            
        except Exception as e:
            logger.error(f"Failed to add documents to PGVector: {e}")
            raise VectorStoreError(f"Failed to add documents: {e}")
    
    async def search(self,
                   query_embedding: List[float],
                   collection_name: str,
                   top_k: int = 5,
                   **kwargs) -> SearchResult:
        """向量相似度搜索"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 根据距离策略选择不同的SQL
            if self.distance_strategy == 'cosine':
                distance_expr = "1 - (embedding <=> :embedding)"
                order_by = "DESC"
            elif self.distance_strategy == 'euclidean':
                distance_expr = "embedding <-> :embedding"
                order_by = "ASC"
            else:  # dot_product
                distance_expr = "embedding <#> :embedding"
                order_by = "DESC"
            
            search_sql = f"""
            SELECT id, content, embedding, metadata, 
                   ({distance_expr}) as similarity
            FROM {self.table_name}
            WHERE collection = :collection
            ORDER BY similarity {order_by}
            LIMIT :limit
            """
            
            async with self._async_engine.connect() as conn:
                result = await conn.execute(
                    text(search_sql),
                    {
                        "embedding": query_embedding,
                        "collection": collection_name,
                        "limit": top_k
                    }
                )
                
                rows = result.fetchall()
                
                documents = []
                scores = []
                distances = []
                
                for row in rows:
                    doc = VectorDocument(
                        id=row.id,
                        content=row.content,
                        embedding=row.embedding.tolist() if hasattr(row.embedding, 'tolist') else row.embedding,
                        metadata=row.metadata,
                        collection=collection_name
                    )
                    documents.append(doc)
                    scores.append(float(row.similarity))
                    # 转换相似度为距离
                    if self.distance_strategy == 'cosine':
                        distances.append(1 - float(row.similarity))
                    else:
                        distances.append(float(row.similarity))
                
                logger.debug(f"PGVector search returned {len(documents)} results")
                
                return SearchResult(
                    documents=documents,
                    scores=scores,
                    distances=distances
                )
                
        except Exception as e:
            logger.error(f"PGVector search error: {e}")
            raise VectorStoreError(f"Search failed: {e}")
    
    async def delete_documents(self,
                             document_ids: List[str],
                             collection_name: str) -> int:
        """删除指定文档"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            delete_sql = f"""
            DELETE FROM {self.table_name} 
            WHERE id = ANY(:ids) AND collection = :collection
            """
            
            async with self._async_engine.begin() as conn:
                result = await conn.execute(
                    text(delete_sql),
                    {"ids": document_ids, "collection": collection_name}
                )
                
                deleted_count = result.rowcount
                logger.debug(f"Deleted {deleted_count} documents from collection '{collection_name}'")
                return deleted_count
                
        except Exception as e:
            logger.error(f"Failed to delete documents from PGVector: {e}")
            raise VectorStoreError(f"Delete failed: {e}")
    
    async def get_document(self, document_id: str, collection_name: str) -> Optional[VectorDocument]:
        """获取单个文档"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            select_sql = f"""
            SELECT id, content, embedding, metadata
            FROM {self.table_name}
            WHERE id = :id AND collection = :collection
            """
            
            async with self._async_engine.connect() as conn:
                result = await conn.execute(
                    text(select_sql),
                    {"id": document_id, "collection": collection_name}
                )
                
                row = result.fetchone()
                if row:
                    return VectorDocument(
                        id=row.id,
                        content=row.content,
                        embedding=row.embedding.tolist() if hasattr(row.embedding, 'tolist') else row.embedding,
                        metadata=row.metadata,
                        collection=collection_name
                    )
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get document from PGVector: {e}")
            raise VectorStoreError(f"Get document failed: {e}")

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("pgvector", PGVectorStore)