"""Elasticsearch存储服务实现"""

import asyncio
from typing import List, Optional, Dict, Any
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk
import logging

from ..utils.exceptions import VectorStoreError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class ElasticsearchService:
    """Elasticsearch 8.0存储服务 - 用于QA问答对的结构化存储"""
    
    def __init__(self):
        self.client: Optional[AsyncElasticsearch] = None
        self.es_config = get_settings().database.elasticsearch
        self.index_name = "qa_pairs"
        self._initialized = False
    
    async def initialize(self) -> None:
        """初始化Elasticsearch客户端"""
        try:
            # 创建异步客户端
            self.client = AsyncElasticsearch(
                hosts=self.es_config['hosts'],
                basic_auth=(self.es_config['username'], self.es_config['password']),
                request_timeout=self.es_config.get('timeout', 30),
                max_retries=self.es_config.get('max_retries', 3),
                retry_on_timeout=self.es_config.get('retry_on_timeout', True),
                verify_certs=False  # 开发环境设置，生产环境应该设为True
            )
            
            # 检查连接
            await self.client.ping()
            
            # 创建索引（如果不存在）
            await self._create_index()
            
            self._initialized = True
            logger.info("Elasticsearch service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch service: {e}")
            raise VectorStoreError(f"Elasticsearch initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.client:
            await self.client.close()
        self.client = None
        self._initialized = False
        logger.info("Elasticsearch service cleaned up")
    
    async def _create_index(self) -> None:
        """创建QA问答对索引"""
        index_mapping = {
            "mappings": {
                "properties": {
                    "question": {
                        "type": "text",
                        "analyzer": "ik_max_word",  # 中文分词
                        "search_analyzer": "ik_smart"
                    },
                    "answer": {
                        "type": "text",
                        "analyzer": "ik_max_word",
                        "search_analyzer": "ik_smart"
                    },
                    "collection": {
                        "type": "keyword"
                    },
                    "document_source": {
                        "type": "keyword"
                    },
                    "chunk_id": {
                        "type": "keyword"
                    },
                    "confidence": {
                        "type": "float"
                    },
                    "tags": {
                        "type": "keyword"
                    },
                    "created_at": {
                        "type": "date"
                    },
                    "updated_at": {
                        "type": "date"
                    },
                    "metadata": {
                        "type": "object",
                        "enabled": False  # 动态字段，不建立索引
                    }
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 1,
                "analysis": {
                    "analyzer": {
                        "ik_max_word": {
                            "type": "custom",
                            "tokenizer": "ik_max_word"
                        },
                        "ik_smart": {
                            "type": "custom",
                            "tokenizer": "ik_smart"
                        }
                    }
                }
            }
        }
        
        # 检查索引是否存在
        exists = await self.client.indices.exists(index=self.index_name)
        
        if not exists:
            await self.client.indices.create(
                index=self.index_name,
                body=index_mapping
            )
            logger.info(f"Created Elasticsearch index: {self.index_name}")
        else:
            logger.info(f"Elasticsearch index {self.index_name} already exists")
    
    async def store_qa_pair(self,
                           question: str,
                           answer: str,
                           collection: str,
                           document_source: Optional[str] = None,
                           chunk_id: Optional[str] = None,
                           confidence: Optional[float] = None,
                           tags: Optional[List[str]] = None,
                           metadata: Optional[Dict[str, Any]] = None) -> str:
        """存储QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            import datetime
            
            doc = {
                "question": question,
                "answer": answer,
                "collection": collection,
                "document_source": document_source,
                "chunk_id": chunk_id,
                "confidence": confidence,
                "tags": tags or [],
                "created_at": datetime.datetime.now().isoformat(),
                "updated_at": datetime.datetime.now().isoformat(),
                "metadata": metadata or {}
            }
            
            # 生成唯一ID
            from uuid import uuid4
            doc_id = str(uuid4())
            
            # 存储文档
            await self.client.index(
                index=self.index_name,
                id=doc_id,
                document=doc
            )
            
            logger.debug(f"Stored QA pair with ID: {doc_id}")
            return doc_id
            
        except Exception as e:
            logger.error(f"Failed to store QA pair: {e}")
            raise VectorStoreError(f"Failed to store QA pair: {e}")
    
    async def search_qa_pairs(self,
                            query: str,
                            collection: Optional[str] = None,
                            tags: Optional[List[str]] = None,
                            size: int = 10,
                            min_confidence: Optional[float] = None) -> List[Dict[str, Any]]:
        """搜索QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 构建查询条件
            must_conditions = [
                {
                    "multi_match": {
                        "query": query,
                        "fields": ["question^2", "answer"],  # 问题权重更高
                        "type": "best_fields"
                    }
                }
            ]
            
            # 添加集合过滤
            if collection:
                must_conditions.append({
                    "term": {"collection": collection}
                })
            
            # 添加标签过滤
            if tags:
                must_conditions.append({
                    "terms": {"tags": tags}
                })
            
            # 添加置信度过滤
            if min_confidence is not None:
                must_conditions.append({
                    "range": {"confidence": {"gte": min_confidence}}
                })
            
            search_body = {
                "query": {
                    "bool": {
                        "must": must_conditions
                    }
                },
                "size": size,
                "_source": {
                    "includes": ["question", "answer", "collection", "document_source", 
                               "chunk_id", "confidence", "tags", "created_at", "metadata"]
                }
            }
            
            # 执行搜索
            response = await self.client.search(
                index=self.index_name,
                body=search_body
            )
            
            # 解析结果
            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['_id'] = hit['_id']
                result['_score'] = hit['_score']
                results.append(result)
            
            logger.debug(f"Elasticsearch search returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Elasticsearch search error: {e}")
            raise VectorStoreError(f"Search failed: {e}")
    
    async def get_qa_pair(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取单个QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            response = await self.client.get(
                index=self.index_name,
                id=doc_id
            )
            
            if response['found']:
                result = response['_source']
                result['_id'] = response['_id']
                return result
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get QA pair: {e}")
            raise VectorStoreError(f"Get QA pair failed: {e}")
    
    async def update_qa_pair(self, doc_id: str, **updates) -> bool:
        """更新QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 添加更新时间
            updates['updated_at'] = datetime.datetime.now().isoformat()
            
            await self.client.update(
                index=self.index_name,
                id=doc_id,
                doc=updates
            )
            
            logger.debug(f"Updated QA pair with ID: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update QA pair: {e}")
            raise VectorStoreError(f"Update QA pair failed: {e}")
    
    async def delete_qa_pair(self, doc_id: str) -> bool:
        """删除QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            await self.client.delete(
                index=self.index_name,
                id=doc_id
            )
            
            logger.debug(f"Deleted QA pair with ID: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete QA pair: {e}")
            raise VectorStoreError(f"Delete QA pair failed: {e}")
    
    async def bulk_store_qa_pairs(self, qa_pairs: List[Dict[str, Any]]) -> List[str]:
        """批量存储QA问答对"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            import datetime
            from uuid import uuid4
            
            actions = []
            doc_ids = []
            
            for pair in qa_pairs:
                doc_id = str(uuid4())
                doc_ids.append(doc_id)
                
                action = {
                    "_index": self.index_name,
                    "_id": doc_id,
                    "_source": {
                        "question": pair.get("question"),
                        "answer": pair.get("answer"),
                        "collection": pair.get("collection"),
                        "document_source": pair.get("document_source"),
                        "chunk_id": pair.get("chunk_id"),
                        "confidence": pair.get("confidence"),
                        "tags": pair.get("tags", []),
                        "created_at": datetime.datetime.now().isoformat(),
                        "updated_at": datetime.datetime.now().isoformat(),
                        "metadata": pair.get("metadata", {})
                    }
                }
                actions.append(action)
            
            # 执行批量操作
            success_count, failed_count = await async_bulk(
                self.client,
                actions,
                max_retries=3,
                initial_backoff=2
            )
            
            logger.info(f"Bulk stored {success_count} QA pairs, {failed_count} failed")
            return doc_ids
            
        except Exception as e:
            logger.error(f"Failed to bulk store QA pairs: {e}")
            raise VectorStoreError(f"Bulk store failed: {e}")
    
    @property
    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        return self._initialized

# 全局实例
es_service = ElasticsearchService()


def get_es_service() -> ElasticsearchService:
    """获取全局Elasticsearch服务实例"""
    return es_service