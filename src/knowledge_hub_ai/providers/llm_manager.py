"""LLM提供者管理器"""

from typing import Dict, Optional
import logging

from .base import BaseLLMProvider, ProviderConfig, ProviderType, ProviderFactory
from ..utils.exceptions import ProviderNotFoundError, ProviderInitializationError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class LLMProviderManager:
    """LLM提供者管理器 - 负责LLM提供者的创建和管理"""
    
    def __init__(self):
        self._providers: Dict[str, BaseLLMProvider] = {}
        self._default_provider: Optional[str] = None
        self._load_providers()
    
    def _load_providers(self) -> None:
        """加载配置中的LLM提供者"""
        settings = get_settings()
        llm_config = settings.models.llm
        
        provider_name = llm_config.get('provider', 'mock')
        provider_configs = llm_config.get(provider_name, {})
        
        try:
            # 创建提供者配置
            config = ProviderConfig(
                provider_name=provider_name,
                provider_type=ProviderType.LLM,
                config=provider_configs
            )
            
            # 创建提供者实例
            provider = ProviderFactory.create(provider_name, config)
            self._providers[provider_name] = provider
            self._default_provider = provider_name
            
            logger.info(f"Loaded LLM provider: {provider_name}")
            
        except Exception as e:
            logger.error(f"Failed to load LLM provider {provider_name}: {e}")
            raise ProviderInitializationError(f"LLM provider initialization failed: {e}")
    
    async def get_provider(self, provider_name: Optional[str] = None) -> BaseLLMProvider:
        """获取LLM提供者实例"""
        name = provider_name or self._default_provider
        
        if not name:
            raise ProviderNotFoundError("No LLM provider configured")
        
        if name not in self._providers:
            raise ProviderNotFoundError(f"LLM provider '{name}' not found")
        
        provider = self._providers[name]
        
        # 确保提供者已初始化
        if not provider.is_initialized:
            await provider.initialize()
        
        return provider
    
    async def get_smart_provider(self, question_complexity: str, preferred_provider: Optional[str] = None) -> BaseLLMProvider:
        """根据问题复杂度和偏好智能选择提供者
        
        Args:
            question_complexity: 问题复杂度 ('simple' 或 'complex')
            preferred_provider: 偏好的提供者名称 (qwen, gemini, claude, mock)
            
        Returns:
            合适的LLM提供者实例
        """
        settings = get_settings()
        llm_config = settings.models.llm
        
        # 根据复杂度选择模型
        if question_complexity == 'simple':
            model_key = 'flash'
        else:  # complex
            model_key = 'max'
        
        # 获取提供者名称（优先使用偏好提供者）
        provider_name = preferred_provider or llm_config.get('provider', 'mock')
        
        # 检查提供者是否支持模型切换
        supported_providers = ['qwen', 'gemini', 'claude']
        
        if provider_name in supported_providers:
            provider_config = llm_config.get(provider_name, {})
            models = provider_config.get('models', {})
            
            if model_key in models:
                # 创建特定模型的提供者实例
                config = ProviderConfig(
                    provider_name=provider_name,
                    provider_type=ProviderType.LLM,
                    config={**provider_config, 'default_model': models[model_key]}
                )
                
                provider_key = f"{provider_name}_{model_key}"
                if provider_key not in self._providers:
                    provider = ProviderFactory.create(provider_name, config)
                    self._providers[provider_key] = provider
                else:
                    provider = self._providers[provider_key]
                
                if not provider.is_initialized:
                    await provider.initialize()
                
                return provider
        
        # 默认情况下返回默认提供者
        return await self.get_provider(provider_name)
    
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
        logger.info("All LLM providers cleaned up")

# 全局实例
llm_manager = LLMProviderManager()


def get_llm_manager() -> LLMProviderManager:
    """获取全局LLM管理器实例"""
    return llm_manager