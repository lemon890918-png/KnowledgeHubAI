"""Qwen LLM提供者实现"""

import asyncio
from typing import Dict, List, Optional, AsyncGenerator
import dashscope
from dashscope import Generation
import logging

from .base import BaseLLMProvider, LLMResponse, ProviderConfig, ProviderType
from ..utils.exceptions import ModelError, TimeoutError, RateLimitError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class QwenProvider(BaseLLMProvider):
    """阿里云千问LLM提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.client = None
        self.models = config.config.get('models', {})
        self.default_model = config.config.get('default_model', 'qwen-plus')
        self.api_key = config.config.get('api_key')
        self.base_url = config.config.get('base_url')
        
    async def initialize(self) -> None:
        """初始化Qwen客户端"""
        if not self.api_key:
            raise ModelError("Qwen API key is required")
        
        try:
            # 设置API密钥
            dashscope.api_key = self.api_key
            
            # 如果有自定义base_url，设置它
            if self.base_url:
                dashscope.base_http_api_url = self.base_url
                
            self._initialized = True
            logger.info("Qwen provider initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Qwen provider: {e}")
            raise ModelError(f"Qwen provider initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        self.client = None
        self._initialized = False
        logger.info("Qwen provider cleaned up")
    
    def get_provider_info(self) -> Dict[str, any]:
        """获取提供者信息"""
        return {
            "provider": "qwen",
            "models": list(self.models.values()),
            "default_model": self.default_model,
            "base_url": self.base_url
        }
    
    async def generate(self,
                      prompt: str,
                      system_prompt: Optional[str] = None,
                      temperature: Optional[float] = None,
                      max_tokens: Optional[int] = None,
                      **kwargs) -> LLMResponse:
        """生成文本"""
        if not self.is_initialized:
            await self.initialize()
        
        # 调试日志
        logger.info(f"Qwen generate called with prompt length: {len(prompt)}")
        logger.info(f"Current dashscope api_key: {getattr(dashscope, 'api_key', 'NOT_SET')}[:10]...")
        
        try:
            # 构建消息
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature or self.config.config.get('temperature', 0.7),
                "max_tokens": max_tokens or self.config.config.get('max_tokens', 2048),
            }
            
            # 添加其他参数
            for key, value in kwargs.items():
                if key not in ['model']:
                    params[key] = value
            
            logger.debug(f"Calling Qwen API with model: {model}")
            
            # 调用API
            logger.info(f"Calling Qwen API with params: model={params.get('model')}, temperature={params.get('temperature')}")
            response = Generation.call(**params)
            
            logger.info(f"Qwen API response status: {response.status_code}")
            if hasattr(response, 'message'):
                logger.info(f"Qwen API response message: {response.message}")
            
            if response.status_code != 200:
                raise ModelError(f"Qwen API error: {response.message}")
            
            # 解析响应
            content = response.output.text
            usage = {
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            return LLMResponse(
                content=content,
                model=model,
                usage=usage,
                finish_reason=response.output.finish_reason,
                extra_info={"request_id": response.request_id}
            )
            
        except dashscope.common.error.AuthenticationError as e:
            logger.error(f"Qwen authentication error: {e}")
            raise ModelError(f"Invalid Qwen API key: {e}")
        except dashscope.common.error.RequestFailure as e:
            logger.warning(f"Qwen request failure: {e}")
            raise RateLimitError(f"Qwen request failed: {e}")
        except dashscope.common.error.TimeoutException as e:
            logger.error(f"Qwen timeout error: {e}")
            raise TimeoutError(f"Qwen request timeout: {e}")
        except Exception as e:
            logger.error(f"Qwen generation error: {e}")
            raise ModelError(f"Qwen generation failed: {e}")
    
    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """聊天对话"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature or self.config.config.get('temperature', 0.7),
                "max_tokens": max_tokens or self.config.config.get('max_tokens', 2048),
            }
            
            # 添加其他参数
            for key, value in kwargs.items():
                if key not in ['model']:
                    params[key] = value
            
            logger.debug(f"Calling Qwen chat API with model: {model}")
            
            # 调用API
            response = Generation.call(**params)
            
            if response.status_code != 200:
                raise ModelError(f"Qwen API error: {response.message}")
            
            # 解析响应
            content = response.output.text
            usage = {
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            return LLMResponse(
                content=content,
                model=model,
                usage=usage,
                finish_reason=response.output.finish_reason,
                extra_info={"request_id": response.request_id}
            )
            
        except Exception as e:
            logger.error(f"Qwen chat error: {e}")
            raise ModelError(f"Qwen chat failed: {e}")
    
    async def stream_generate(self,
                            prompt: str,
                            system_prompt: Optional[str] = None,
                            temperature: Optional[float] = None,
                            max_tokens: Optional[int] = None,
                            **kwargs) -> AsyncGenerator[str, None]:
        """流式生成文本"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 构建消息
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature or self.config.config.get('temperature', 0.7),
                "max_tokens": max_tokens or self.config.config.get('max_tokens', 2048),
                "stream": True,
            }
            
            # 添加其他参数
            for key, value in kwargs.items():
                if key not in ['model']:
                    params[key] = value
            
            logger.debug(f"Calling Qwen streaming API with model: {model}")
            
            # 流式调用API
            responses = Generation.call(**params)
            
            for response in responses:
                if response.status_code != 200:
                    raise ModelError(f"Qwen streaming API error: {response.message}")
                
                if hasattr(response.output, 'text') and response.output.text:
                    yield response.output.text
                    
        except Exception as e:
            logger.error(f"Qwen streaming error: {e}")
            raise ModelError(f"Qwen streaming failed: {e}")

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("qwen", QwenProvider)