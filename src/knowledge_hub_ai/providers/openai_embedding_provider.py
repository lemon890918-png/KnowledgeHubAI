"""OpenAI Embedding提供者实现"""

import asyncio
from typing import List, Optional
import openai
from openai import AsyncOpenAI
import logging

from .base import BaseEmbeddingProvider, EmbeddingResult, ProviderConfig, ProviderType
from ..utils.exceptions import EmbeddingError, AuthenticationError, RateLimitError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """OpenAI Embedding提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.client: Optional[AsyncOpenAI] = None
        self.api_key = config.config.get('api_key')
        self.model_name = config.config.get('model_name', 'text-embedding-ada-002')
        self.dimension = config.config.get('dimension', 1536)  # ada-002的默认维度
        self.batch_size = config.config.get('batch_size', 32)
        
    async def initialize(self) -> None:
        """初始化OpenAI客户端"""
        if not self.api_key:
            raise AuthenticationError("OpenAI API key is required")
        
        try:
            self.client = AsyncOpenAI(api_key=self.api_key)
            self._initialized = True
            logger.info("OpenAI embedding provider initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI provider: {e}")
            raise EmbeddingError(f"OpenAI provider initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.client:
            await self.client.close()
        self.client = None
        self._initialized = False
        logger.info("OpenAI embedding provider cleaned up")
    
    def get_provider_info(self) -> dict:
        """获取提供者信息"""
        return {
            "provider": "openai",
            "model_name": self.model_name,
            "dimension": self.dimension,
            "batch_size": self.batch_size
        }
    
    async def embed_text(self, text: str, **kwargs) -> List[float]:
        """对单个文本进行向量化"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            response = await self.client.embeddings.create(
                input=text,
                model=self.model_name,
                **kwargs
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except openai.AuthenticationError as e:
            logger.error(f"OpenAI authentication error: {e}")
            raise AuthenticationError(f"Invalid OpenAI API key: {e}")
        except openai.RateLimitError as e:
            logger.warning(f"OpenAI rate limit exceeded: {e}")
            raise RateLimitError(f"OpenAI rate limit exceeded: {e}")
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise EmbeddingError(f"OpenAI API error: {e}")
        except Exception as e:
            logger.error(f"OpenAI embedding error: {e}")
            raise EmbeddingError(f"Failed to generate embedding: {e}")
    
    async def embed_batch(self, texts: List[str], **kwargs) -> EmbeddingResult:
        """批量向量化文本"""
        if not self.is_initialized:
            await self.initialize()
        
        if not texts:
            return EmbeddingResult(
                embeddings=[],
                texts=[],
                model=self.model_name,
                dimensions=self.dimension
            )
        
        try:
            # OpenAI API一次只能处理一个文本，所以需要逐个处理
            embeddings = []
            total_tokens = 0
            
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i:i + self.batch_size]
                
                # 并行处理批次内的文本
                tasks = [self.embed_text(text) for text in batch]
                batch_embeddings = await asyncio.gather(*tasks, return_exceptions=True)
                
                for j, result in enumerate(batch_embeddings):
                    if isinstance(result, Exception):
                        logger.error(f"Embedding failed for text {i+j}: {result}")
                        # 使用零向量作为回退
                        embeddings.append([0.0] * self.dimension)
                    else:
                        embeddings.append(result)
                        total_tokens += len(batch[j]) // 4  # 粗略估计token数
            
            usage = {
                "total_tokens": total_tokens,
                "texts_processed": len(texts),
                "successful_embeddings": len([e for e in embeddings if any(e)])
            }
            
            return EmbeddingResult(
                embeddings=embeddings,
                texts=texts,
                model=self.model_name,
                dimensions=self.dimension,
                usage=usage
            )
            
        except Exception as e:
            logger.error(f"OpenAI batch embedding error: {e}")
            raise EmbeddingError(f"Failed to generate batch embeddings: {e}")
    
    @property
    def dimension(self) -> int:
        """获取向量维度"""
        return self._dimension
    
    @dimension.setter
    def dimension(self, value: int):
        """设置向量维度"""
        self._dimension = value

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("openai", OpenAIEmbeddingProvider)