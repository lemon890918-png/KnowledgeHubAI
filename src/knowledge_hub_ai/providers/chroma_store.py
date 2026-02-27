"""Chroma向量存储提供者实现"""

import asyncio
from typing import List, Optional, Dict, Any
import chromadb
from chromadb.config import Settings
import logging

from .base import BaseVectorStore, VectorDocument, SearchResult, ProviderConfig, ProviderType
from ..utils.exceptions import VectorStoreError
from ..config.settings import get_settings
from .embedding_manager import get_embedding_manager

logger = logging.getLogger(__name__)


class ChromaStore(BaseVectorStore):
    """ChromaDB向量存储提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.client = None
        self.persist_directory = config.config.get('persist_directory', './data/chroma')
        self.collection_name = config.config.get('collection_name', 'knowledge_base')
        self.distance_strategy = config.config.get('distance_strategy', 'cosine')
        self.collections = {}  # 缓存集合实例
        
    async def initialize(self) -> None:
        """初始化Chroma客户端"""
        try:
            # 创建Chroma客户端
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            self._initialized = True
            logger.info(f"Chroma store initialized with persistence directory: {self.persist_directory}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Chroma store: {e}")
            raise VectorStoreError(f"Chroma initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        # Chroma客户端没有显式的清理方法
        self.client = None
        self.collections.clear()
        self._initialized = False
        logger.info("Chroma store cleaned up")
    
    def get_provider_info(self) -> Dict[str, Any]:
        """获取提供者信息"""
        return {
            "provider": "chroma",
            "persist_directory": self.persist_directory,
            "collection_name": self.collection_name,
            "distance_strategy": self.distance_strategy
        }
    
    async def _get_or_create_collection(self, collection_name: str):
        """获取或创建集合"""
        if collection_name in self.collections:
            return self.collections[collection_name]
        
        try:
            # 获取embedding维度
            embedding_manager = get_embedding_manager()
            embedding_dim = embedding_manager.get_dimension()
            
            # 创建或获取集合
            collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={
                    "dimension": embedding_dim,
                    "distance_strategy": self.distance_strategy
                }
            )
            
            self.collections[collection_name] = collection
            return collection
            
        except Exception as e:
            logger.error(f"Failed to get/create collection '{collection_name}': {e}")
            raise VectorStoreError(f"Collection operation failed: {e}")
    
    async def create_collection(self, collection_name: str, **kwargs) -> None:
        """创建集合"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            await self._get_or_create_collection(collection_name)
            logger.info(f"Collection '{collection_name}' created/verified in Chroma")
            
        except Exception as e:
            logger.error(f"Failed to create collection '{collection_name}': {e}")
            raise VectorStoreError(f"Create collection failed: {e}")
    
    async def delete_collection(self, collection_name: str) -> None:
        """删除集合"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            self.client.delete_collection(name=collection_name)
            if collection_name in self.collections:
                del self.collections[collection_name]
            logger.info(f"Collection '{collection_name}' deleted from Chroma")
            
        except Exception as e:
            logger.error(f"Failed to delete collection '{collection_name}': {e}")
            raise VectorStoreError(f"Delete collection failed: {e}")
    
    async def add_documents(self,
                          documents: List[VectorDocument],
                          collection_name: str,
                          **kwargs) -> List[str]:
        """添加文档到向量存储"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            collection = await self._get_or_create_collection(collection_name)
            
            # 准备数据
            ids = [doc.id for doc in documents]
            embeddings = [doc.embedding for doc in documents]
            documents_content = [doc.content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            # 添加到集合
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents_content,
                metadatas=metadatas
            )
            
            logger.debug(f"Added {len(ids)} documents to collection '{collection_name}'")
            return ids
            
        except Exception as e:
            logger.error(f"Failed to add documents to Chroma: {e}")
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
            collection = await self._get_or_create_collection(collection_name)
            
            # 执行搜索
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=int(top_k),
                include=["documents", "metadatas", "distances"]
            )
            
            # 解析结果
            documents = []
            scores = []
            distances = []
            
            if results['ids'][0]:  # 检查是否有结果
                for i, doc_id in enumerate(results['ids'][0]):
                    # 计算相似度分数（Chroma返回距离，需要转换）
                    distance = results['distances'][0][i]
                    if self.distance_strategy == 'cosine':
                        similarity = 1 - distance  # 余弦距离转相似度
                    else:
                        similarity = 1 / (1 + distance)  # 其他距离转相似度
                    
                    doc = VectorDocument(
                        id=doc_id,
                        content=results['documents'][0][i],
                        embedding=query_embedding,  # 查询向量，实际文档向量不可获取
                        metadata=results['metadatas'][0][i] if results['metadatas'][0] else {},
                        collection=collection_name
                    )
                    
                    documents.append(doc)
                    scores.append(similarity)
                    distances.append(distance)
            
            logger.debug(f"Chroma search returned {len(documents)} results")
            
            return SearchResult(
                documents=documents,
                scores=scores,
                distances=distances
            )
            
        except Exception as e:
            logger.error(f"Chroma search error: {e}")
            raise VectorStoreError(f"Search failed: {e}")
    
    async def delete_documents(self,
                             document_ids: List[str],
                             collection_name: str) -> int:
        """删除指定文档"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            collection = await self._get_or_create_collection(collection_name)
            
            # 删除文档
            collection.delete(ids=document_ids)
            
            deleted_count = len(document_ids)
            logger.debug(f"Deleted {deleted_count} documents from collection '{collection_name}'")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to delete documents from Chroma: {e}")
            raise VectorStoreError(f"Delete failed: {e}")
    
    async def get_document(self, document_id: str, collection_name: str) -> Optional[VectorDocument]:
        """获取单个文档"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            collection = await self._get_or_create_collection(collection_name)
            
            # 获取文档
            results = collection.get(
                ids=[document_id],
                include=["documents", "metadatas"]
            )
            
            if results['ids']:
                return VectorDocument(
                    id=results['ids'][0],
                    content=results['documents'][0],
                    embedding=[],  # Chroma不直接返回embedding
                    metadata=results['metadatas'][0] if results['metadatas'] else {},
                    collection=collection_name
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get document from Chroma: {e}")
            raise VectorStoreError(f"Get document failed: {e}")

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("chroma", ChromaStore)