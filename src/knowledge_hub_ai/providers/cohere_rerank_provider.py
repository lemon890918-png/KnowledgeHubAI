"""Cohere Rerank提供者实现"""

import asyncio
from typing import List, Optional
import cohere
import logging

from .base import BaseRerankProvider, RerankResult, ProviderConfig, ProviderType
from ..utils.exceptions import RerankError, AuthenticationError, RateLimitError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class CohereRerankProvider(BaseRerankProvider):
    """Cohere Rerank提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.client: Optional[cohere.Client] = None
        self.api_key = config.config.get('api_key')
        self.model_name = config.config.get('model_name', 'rerank-multilingual-v2.0')
        self.top_k = config.config.get('top_k', 10)
        
    async def initialize(self) -> None:
        """初始化Cohere客户端"""
        if not self.api_key:
            raise AuthenticationError("Cohere API key is required")
        
        try:
            self.client = cohere.Client(api_key=self.api_key)
            self._initialized = True
            logger.info("Cohere rerank provider initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Cohere provider: {e}")
            raise RerankError(f"Cohere provider initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        # Cohere客户端没有显式的清理方法
        self.client = None
        self._initialized = False
        logger.info("Cohere rerank provider cleaned up")
    
    def get_provider_info(self) -> dict:
        """获取提供者信息"""
        return {
            "provider": "cohere",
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
            
            # 调用Cohere rerank API
            response = self.client.rerank(
                query=query,
                documents=documents,
                top_n=actual_top_k,
                model=self.model_name,
                **kwargs
            )
            
            # 解析结果
            reranked_documents = []
            scores = []
            indices = []
            
            for result in response.results:
                reranked_documents.append(documents[result.index])
                scores.append(result.relevance_score)
                indices.append(result.index)
            
            logger.debug(f"Cohere rerank completed: {len(reranked_documents)} documents")
            
            return RerankResult(
                query=query,
                documents=reranked_documents,
                scores=scores,
                indices=indices,
                model=self.model_name
            )
            
        except cohere.errors.CohereAPIError as e:
            if "invalid api key" in str(e).lower():
                logger.error(f"Cohere authentication error: {e}")
                raise AuthenticationError(f"Invalid Cohere API key: {e}")
            elif "rate limit" in str(e).lower():
                logger.warning(f"Cohere rate limit exceeded: {e}")
                raise RateLimitError(f"Cohere rate limit exceeded: {e}")
            else:
                logger.error(f"Cohere API error: {e}")
                raise RerankError(f"Cohere API error: {e}")
        except Exception as e:
            logger.error(f"Cohere rerank error: {e}")
            raise RerankError(f"Failed to rerank documents: {e}")

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("cohere", CohereRerankProvider)