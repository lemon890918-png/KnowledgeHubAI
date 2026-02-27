"""向量存储管理器"""

from typing import Dict, Optional
import logging

from .base import BaseVectorStore, ProviderConfig, ProviderType, ProviderFactory
from ..utils.exceptions import ProviderNotFoundError, ProviderInitializationError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """向量存储管理器 - 负责向量存储提供者的创建和管理"""
    
    def __init__(self):
        self._providers: Dict[str, BaseVectorStore] = {}
        self._default_provider: Optional[str] = None
        self._load_providers()
    
    def _load_providers(self) -> None:
        """加载配置中的向量存储提供者"""
        settings = get_settings()
        vector_config = settings.vector_store
        
        provider_name = 'chroma'
        provider_configs = getattr(vector_config, provider_name, {})
        
        try:
            # 创建提供者配置
            config = ProviderConfig(
                provider_name=provider_name,
                provider_type=ProviderType.VECTOR_STORE,
                config=provider_configs
            )
            
            # 创建提供者实例
            provider = ProviderFactory.create(provider_name, config)
            self._providers[provider_name] = provider
            self._default_provider = provider_name
            
            logger.info(f"Loaded Vector Store provider: {provider_name}")
            
        except Exception as e:
            logger.error(f"Failed to load Vector Store provider {provider_name}: {e}")
            raise ProviderInitializationError(f"Vector Store provider initialization failed: {e}")
    
    async def get_provider(self, provider_name: Optional[str] = None) -> BaseVectorStore:
        """获取向量存储提供者实例"""
        name = provider_name or self._default_provider
        
        if not name:
            raise ProviderNotFoundError("No Vector Store provider configured")
        
        if name not in self._providers:
            raise ProviderNotFoundError(f"Vector Store provider '{name}' not found")
        
        provider = self._providers[name]
        
        # 确保提供者已初始化
        if not provider.is_initialized:
            await provider.initialize()
        
        return provider
    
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
        logger.info("All Vector Store providers cleaned up")

# 全局实例
vector_store_manager = VectorStoreManager()


def get_vector_store_manager() -> VectorStoreManager:
    """获取全局向量存储管理器实例"""
    return vector_store_manager