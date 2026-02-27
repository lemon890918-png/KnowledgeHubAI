"""Anthropic Claude LLM提供者"""

import asyncio
import json
from typing import Dict, List, Optional, AsyncGenerator
import aiohttp
from .base import BaseLLMProvider, ProviderConfig, LLMResponse
from ..utils.exceptions import ModelError, RateLimitError, AuthenticationError
from ..config.logging_config import get_logger

logger = get_logger(__name__)


class ClaudeProvider(BaseLLMProvider):
    """Anthropic Claude LLM提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.session: Optional[aiohttp.ClientSession] = None
        self.models = config.config.get('models', {})
        self.default_model = config.config.get('default_model', 'claude-3-haiku-20240307')
        self.api_key = config.config.get('api_key')
        self.base_url = config.config.get('base_url', 'https://api.anthropic.com/v1')
        self.temperature = config.config.get('temperature', 0.7)
        self.max_tokens = config.config.get('max_tokens', 2048)
        
    async def initialize(self) -> None:
        """初始化Claude客户端"""
        if not self.api_key:
            raise ModelError("Claude API key is required")
        
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300),
                headers={
                    'Content-Type': 'application/json',
                    'x-api-key': self.api_key,
                    'anthropic-version': '2023-06-01'
                }
            )
            self._initialized = True
            logger.info("Claude provider initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Claude provider: {e}")
            raise ModelError(f"Claude provider initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.session:
            await self.session.close()
        self.session = None
        self._initialized = False
        logger.info("Claude provider cleaned up")
    
    def get_provider_info(self) -> Dict[str, any]:
        """获取提供者信息"""
        return {
            "provider": "claude",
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
        
        try:
            # 构建消息
            messages = [{"role": "user", "content": prompt}]
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature or self.temperature,
                "max_tokens": max_tokens or self.max_tokens,
            }
            
            # 添加系统提示
            if system_prompt:
                params["system"] = system_prompt
            
            # 构建API URL
            url = f"{self.base_url}/messages"
            
            logger.debug(f"Calling Claude API with model: {model}")
            
            # 调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Claude API key")
                elif response.status == 429:
                    raise RateLimitError("Claude rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Claude API error {response.status}: {error_text}")
                
                result = await response.json()
                
                # 解析响应
                content = result['content'][0]['text']
                
                # 提取使用统计
                usage = {
                    "prompt_tokens": result.get('usage', {}).get('input_tokens', 0),
                    "completion_tokens": result.get('usage', {}).get('output_tokens', 0),
                    "total_tokens": result.get('usage', {}).get('input_tokens', 0) + 
                                  result.get('usage', {}).get('output_tokens', 0)
                }
                
                return LLMResponse(
                    content=content,
                    model=model,
                    usage=usage,
                    finish_reason=result.get('stop_reason', 'end_turn')
                )
                
        except aiohttp.ClientError as e:
            logger.error(f"Claude API client error: {e}")
            raise ModelError(f"Claude API request failed: {e}")
        except Exception as e:
            logger.error(f"Claude generation error: {e}")
            raise ModelError(f"Claude generation failed: {e}")
    
    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """聊天对话"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 转换消息格式（Claude不支持system角色，需要特殊处理）
            claude_messages = []
            system_message = None
            
            for msg in messages:
                role = msg.get('role', '')
                content = msg.get('content', '')
                
                if role == 'system':
                    system_message = content
                else:
                    claude_messages.append({
                        "role": "assistant" if role == 'assistant' else "user",
                        "content": content
                    })
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": claude_messages,
                "temperature": temperature or self.temperature,
                "max_tokens": max_tokens or self.max_tokens,
            }
            
            # 添加系统提示
            if system_message:
                params["system"] = system_message
            
            # 构建API URL
            url = f"{self.base_url}/messages"
            
            logger.debug(f"Calling Claude chat API with model: {model}")
            
            # 调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Claude API key")
                elif response.status == 429:
                    raise RateLimitError("Claude rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Claude API error {response.status}: {error_text}")
                
                result = await response.json()
                
                # 解析响应
                content = result['content'][0]['text']
                
                # 提取使用统计
                usage = {
                    "prompt_tokens": result.get('usage', {}).get('input_tokens', 0),
                    "completion_tokens": result.get('usage', {}).get('output_tokens', 0),
                    "total_tokens": result.get('usage', {}).get('input_tokens', 0) + 
                                  result.get('usage', {}).get('output_tokens', 0)
                }
                
                return LLMResponse(
                    content=content,
                    model=model,
                    usage=usage,
                    finish_reason=result.get('stop_reason', 'end_turn')
                )
                
        except Exception as e:
            logger.error(f"Claude chat error: {e}")
            raise ModelError(f"Claude chat failed: {e}")
    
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
            messages = [{"role": "user", "content": prompt}]
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature or self.temperature,
                "max_tokens": max_tokens or self.max_tokens,
                "stream": True
            }
            
            # 添加系统提示
            if system_prompt:
                params["system"] = system_prompt
            
            # 构建API URL
            url = f"{self.base_url}/messages"
            
            logger.debug(f"Calling Claude streaming API with model: {model}")
            
            # 流式调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Claude API key")
                elif response.status == 429:
                    raise RateLimitError("Claude rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Claude streaming API error {response.status}: {error_text}")
                
                # 处理流式响应
                async for line in response.content:
                    if line:
                        line_str = line.decode('utf-8').strip()
                        if line_str.startswith('data: '):
                            data_str = line_str[6:]  # 移除 'data: ' 前缀
                            if data_str == '[DONE]':
                                break
                            
                            try:
                                chunk_data = json.loads(data_str)
                                if chunk_data.get('type') == 'content_block_delta':
                                    text_delta = chunk_data.get('delta', {}).get('text', '')
                                    if text_delta:
                                        yield text_delta
                            except (json.JSONDecodeError, KeyError):
                                continue
                                
        except Exception as e:
            logger.error(f"Claude streaming error: {e}")
            raise ModelError(f"Claude streaming failed: {e}")