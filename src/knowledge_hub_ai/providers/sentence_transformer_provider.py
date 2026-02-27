"""Sentence Transformers Embedding提供者实现"""

import asyncio
from typing import List, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import logging

from .base import BaseEmbeddingProvider, EmbeddingResult, ProviderConfig, ProviderType
from ..utils.exceptions import EmbeddingError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class SentenceTransformerProvider(BaseEmbeddingProvider):
    """Sentence Transformers Embedding提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.model: Optional[SentenceTransformer] = None
        self.model_name = config.config.get('model_name', 'sentence-transformers/all-MiniLM-L6-v2')
        self.cache_folder = config.config.get('cache_folder', './models/embeddings')
        self.normalize_embeddings = config.config.get('normalize_embeddings', True)
        self.batch_size = config.config.get('batch_size', 32)
        self.dimension = config.config.get('dimension', 384)
        
    async def initialize(self) -> None:
        """初始化Sentence Transformer模型"""
        try:
            logger.info(f"Loading Sentence Transformer model: {self.model_name}")
            
            # 异步加载模型
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None, 
                lambda: SentenceTransformer(
                    self.model_name,
                    cache_folder=self.cache_folder
                )
            )
            
            # 更新实际维度
            sample_embedding = self.model.encode(["test"], show_progress_bar=False)
            self.dimension = len(sample_embedding[0])
            
            self._initialized = True
            logger.info(f"Sentence Transformer provider initialized with dimension {self.dimension}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Sentence Transformer provider: {e}")
            raise EmbeddingError(f"Sentence Transformer initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.model:
            # SentenceTransformer没有显式的清理方法，但我们可以释放引用
            self.model = None
        self._initialized = False
        logger.info("Sentence Transformer provider cleaned up")
    
    def get_provider_info(self) -> dict:
        """获取提供者信息"""
        return {
            "provider": "sentence_transformers",
            "model_name": self.model_name,
            "dimension": self.dimension,
            "normalize_embeddings": self.normalize_embeddings,
            "batch_size": self.batch_size
        }
    
    async def embed_text(self, text: str, **kwargs) -> List[float]:
        """对单个文本进行向量化"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            loop = asyncio.get_event_loop()
            
            # 异步执行embedding
            embedding = await loop.run_in_executor(
                None,
                lambda: self.model.encode(
                    [text],
                    normalize_embeddings=self.normalize_embeddings,
                    show_progress_bar=False,
                    **kwargs
                )[0]
            )
            
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"Embedding generation error: {e}")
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
            loop = asyncio.get_event_loop()
            
            # 异步执行批量embedding
            embeddings = await loop.run_in_executor(
                None,
                lambda: self.model.encode(
                    texts,
                    batch_size=self.batch_size,
                    normalize_embeddings=self.normalize_embeddings,
                    show_progress_bar=len(texts) > 100,
                    **kwargs
                )
            )
            
            # 计算token使用（近似）
            total_chars = sum(len(text) for text in texts)
            estimated_tokens = total_chars // 4  # 粗略估计
            
            usage = {
                "total_characters": total_chars,
                "estimated_tokens": estimated_tokens,
                "texts_processed": len(texts)
            }
            
            return EmbeddingResult(
                embeddings=[emb.tolist() for emb in embeddings],
                texts=texts,
                model=self.model_name,
                dimensions=self.dimension,
                usage=usage
            )
            
        except Exception as e:
            logger.error(f"Batch embedding error: {e}")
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
ProviderFactory.register("sentence_transformers", SentenceTransformerProvider)