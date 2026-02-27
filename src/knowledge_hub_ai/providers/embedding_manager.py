"""Embedding提供者管理器"""

from typing import Dict, Optional
import logging

from .base import BaseEmbeddingProvider, ProviderConfig, ProviderType, ProviderFactory
from ..utils.exceptions import ProviderNotFoundError, ProviderInitializationError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class EmbeddingProviderManager:
    """Embedding提供者管理器 - 负责Embedding提供者的创建和管理"""
    
    def __init__(self):
        self._providers: Dict[str, BaseEmbeddingProvider] = {}
        self._default_provider: Optional[str] = None
        self._load_providers()
    
    def _load_providers(self) -> None:
        """加载配置中的Embedding提供者"""
        settings = get_settings()
        embedding_config = settings.models.embedding
        
        provider_name = embedding_config.get('provider', 'sentence_transformers')
        provider_configs = embedding_config.get(provider_name, {})
        
        try:
            # 创建提供者配置
            config = ProviderConfig(
                provider_name=provider_name,
                provider_type=ProviderType.EMBEDDING,
                config=provider_configs
            )
            
            # 创建提供者实例
            provider = ProviderFactory.create(provider_name, config)
            self._providers[provider_name] = provider
            self._default_provider = provider_name
            
            logger.info(f"Loaded Embedding provider: {provider_name}")
            
        except Exception as e:
            logger.error(f"Failed to load Embedding provider {provider_name}: {e}")
            raise ProviderInitializationError(f"Embedding provider initialization failed: {e}")
    
    async def get_provider(self, provider_name: Optional[str] = None) -> BaseEmbeddingProvider:
        """获取Embedding提供者实例"""
        name = provider_name or self._default_provider
        
        if not name:
            raise ProviderNotFoundError("No Embedding provider configured")
        
        if name not in self._providers:
            raise ProviderNotFoundError(f"Embedding provider '{name}' not found")
        
        provider = self._providers[name]
        
        # 确保提供者已初始化
        if not provider.is_initialized:
            await provider.initialize()
        
        return provider
    
    def get_dimension(self) -> int:
        """获取当前提供者的向量维度"""
        if not self._default_provider:
            raise ProviderNotFoundError("No Embedding provider configured")
        
        provider = self._providers[self._default_provider]
        return getattr(provider, 'dimension', 0)
    
    def get_available_providers(self) -> list:
        """获取可用的提供者列表"""
        return list(self._providers.keys())
    
    async def cleanup(self) -> None:
        """清理所有提供者"""
        for provider in self._providers.values():
            try:
                await provider.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up provider {provider}: {e}")
        
        self._providers.clear()
        self._default_provider = None
        logger.info("All Embedding providers cleaned up")

# 全局实例
embedding_manager = EmbeddingProviderManager()


def get_embedding_manager() -> EmbeddingProviderManager:
    """获取全局Embedding管理器实例"""
    return embedding_manager