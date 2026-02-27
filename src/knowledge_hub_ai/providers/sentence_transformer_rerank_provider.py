"""Sentence Transformers交叉编码器Rerank提供者实现"""

import asyncio
from typing import List, Optional
from sentence_transformers import CrossEncoder
import numpy as np
import logging

from .base import BaseRerankProvider, RerankResult, ProviderConfig, ProviderType
from ..utils.exceptions import RerankError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class SentenceTransformerRerankProvider(BaseRerankProvider):
    """Sentence Transformers交叉编码器Rerank提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.model: Optional[CrossEncoder] = None
        self.model_name = config.config.get('model_name', 'cross-encoder/ms-marco-MiniLM-L-6-v2')
        self.top_k = config.config.get('top_k', 10)
        self.cache_folder = config.config.get('cache_folder', './models/rerank')
        
    async def initialize(self) -> None:
        """初始化交叉编码器模型"""
        try:
            logger.info(f"Loading Sentence Transformer rerank model: {self.model_name}")
            
            # 异步加载模型
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None,
                lambda: CrossEncoder(
                    self.model_name,
                    cache_folder=self.cache_folder,
                    max_length=512  # 限制输入长度
                )
            )
            
            self._initialized = True
            logger.info("Sentence Transformer rerank provider initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Sentence Transformer rerank provider: {e}")
            raise RerankError(f"Sentence Transformer rerank initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.model:
            # 释放模型引用
            self.model = None
        self._initialized = False
        logger.info("Sentence Transformer rerank provider cleaned up")
    
    def get_provider_info(self) -> dict:
        """获取提供者信息"""
        return {
            "provider": "sentence_transformers",
            "model_name": self.model_name,
            "top_k": self.top_k
        }
    
    async def rerank(self,
                    query: str,
                    documents: List[str],
                    top_k: Optional[int] = None,
                    **kwargs) -> RerankResult:
        """对文档进行重排序"""
        if not self.is_initialized:
            await self.initialize()
        
        if not documents:
            return RerankResult(
                query=query,
                documents=[],
                scores=[],
                indices=[]
            )
        
        try:
            # 设置top_k参数
            actual_top_k = top_k or self.top_k
            actual_top_k = min(actual_top_k, len(documents))
            
            # 准备输入对：(query, document)
            pairs = [(query, doc) for doc in documents]
            
            # 异步执行rerank
            loop = asyncio.get_event_loop()
            scores = await loop.run_in_executor(
                None,
                lambda: self.model.predict(
                    pairs,
                    **kwargs
                )
            )
            
            # 排序并获取top-k结果
            # scores是数组，每个元素对应相应文档的相关性分数
            indexed_scores = list(enumerate(scores))
            # 按分数降序排列
            sorted_indices = sorted(indexed_scores, key=lambda x: x[1], reverse=True)
            
            # 获取top-k结果
            top_results = sorted_indices[:actual_top_k]
            
            reranked_documents = [documents[idx] for idx, _ in top_results]
            scores_list = [score for _, score in top_results]
            indices = [idx for idx, _ in top_results]
            
            logger.debug(f"Sentence Transformer rerank completed: {len(reranked_documents)} documents")
            
            return RerankResult(
                query=query,
                documents=reranked_documents,
                scores=scores_list,
                indices=indices,
                model=self.model_name
            )
            
        except Exception as e:
            logger.error(f"Sentence Transformer rerank error: {e}")
            raise RerankError(f"Failed to rerank documents: {e}")

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("sentence_transformers_rerank", SentenceTransformerRerankProvider)