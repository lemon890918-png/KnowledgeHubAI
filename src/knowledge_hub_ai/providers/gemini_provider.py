"""Google Gemini LLM提供者"""

import asyncio
import json
from typing import Dict, List, Optional, AsyncGenerator
import aiohttp
from .base import BaseLLMProvider, ProviderConfig, LLMResponse
from ..utils.exceptions import ModelError, RateLimitError, AuthenticationError
from ..config.logging_config import get_logger

logger = get_logger(__name__)


class GeminiProvider(BaseLLMProvider):
    """Google Gemini LLM提供者"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.session: Optional[aiohttp.ClientSession] = None
        self.models = config.config.get('models', {})
        self.default_model = config.config.get('default_model', 'gemini-pro')
        self.api_key = config.config.get('api_key')
        self.base_url = config.config.get('base_url', 'https://generativelanguage.googleapis.com/v1beta')
        self.temperature = config.config.get('temperature', 0.7)
        self.max_tokens = config.config.get('max_tokens', 2048)
        
    async def initialize(self) -> None:
        """初始化Gemini客户端"""
        if not self.api_key:
            raise ModelError("Gemini API key is required")
        
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300),
                headers={
                    'Content-Type': 'application/json',
                    'x-goog-api-key': self.api_key
                }
            )
            self._initialized = True
            logger.info("Gemini provider initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini provider: {e}")
            raise ModelError(f"Gemini provider initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.session:
            await self.session.close()
        self.session = None
        self._initialized = False
        logger.info("Gemini provider cleaned up")
    
    def get_provider_info(self) -> Dict[str, any]:
        """获取提供者信息"""
        return {
            "provider": "gemini",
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
            contents = []
            if system_prompt:
                contents.append({
                    "role": "user",
                    "parts": [{"text": system_prompt}]
                })
                contents.append({
                    "role": "model",
                    "parts": [{"text": "好的，我理解了。"}]
                })
            
            contents.append({
                "role": "user",
                "parts": [{"text": prompt}]
            })
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature or self.temperature,
                    "maxOutputTokens": max_tokens or self.max_tokens,
                    "topP": 0.8,
                    "topK": 40
                }
            }
            
            # 构建API URL
            url = f"{self.base_url}/models/{model}:generateContent?key={self.api_key}"
            
            logger.debug(f"Calling Gemini API with model: {model}")
            
            # 调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Gemini API key")
                elif response.status == 429:
                    raise RateLimitError("Gemini rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Gemini API error {response.status}: {error_text}")
                
                result = await response.json()
                
                # 解析响应
                if 'candidates' not in result or not result['candidates']:
                    raise ModelError("No candidates in Gemini response")
                
                candidate = result['candidates'][0]
                content = candidate['content']['parts'][0]['text']
                
                # 提取使用统计（如果有的话）
                usage = {}
                if 'usageMetadata' in result:
                    usage_metadata = result['usageMetadata']
                    usage = {
                        "prompt_tokens": usage_metadata.get('promptTokenCount', 0),
                        "completion_tokens": usage_metadata.get('candidatesTokenCount', 0),
                        "total_tokens": usage_metadata.get('totalTokenCount', 0)
                    }
                
                return LLMResponse(
                    content=content,
                    model=model,
                    usage=usage,
                    finish_reason=candidate.get('finishReason', 'STOP')
                )
                
        except aiohttp.ClientError as e:
            logger.error(f"Gemini API client error: {e}")
            raise ModelError(f"Gemini API request failed: {e}")
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            raise ModelError(f"Gemini generation failed: {e}")
    
    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """聊天对话"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 转换消息格式
            contents = []
            for msg in messages:
                role = "user" if msg.get('role') == 'user' else "model"
                contents.append({
                    "role": role,
                    "parts": [{"text": msg.get('content', '')}]
                })
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature or self.temperature,
                    "maxOutputTokens": max_tokens or self.max_tokens,
                    "topP": 0.8,
                    "topK": 40
                }
            }
            
            # 构建API URL
            url = f"{self.base_url}/models/{model}:generateContent?key={self.api_key}"
            
            logger.debug(f"Calling Gemini chat API with model: {model}")
            
            # 调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Gemini API key")
                elif response.status == 429:
                    raise RateLimitError("Gemini rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Gemini API error {response.status}: {error_text}")
                
                result = await response.json()
                
                # 解析响应
                if 'candidates' not in result or not result['candidates']:
                    raise ModelError("No candidates in Gemini response")
                
                candidate = result['candidates'][0]
                content = candidate['content']['parts'][0]['text']
                
                # 提取使用统计
                usage = {}
                if 'usageMetadata' in result:
                    usage_metadata = result['usageMetadata']
                    usage = {
                        "prompt_tokens": usage_metadata.get('promptTokenCount', 0),
                        "completion_tokens": usage_metadata.get('candidatesTokenCount', 0),
                        "total_tokens": usage_metadata.get('totalTokenCount', 0)
                    }
                
                return LLMResponse(
                    content=content,
                    model=model,
                    usage=usage,
                    finish_reason=candidate.get('finishReason', 'STOP')
                )
                
        except Exception as e:
            logger.error(f"Gemini chat error: {e}")
            raise ModelError(f"Gemini chat failed: {e}")
    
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
            contents = []
            if system_prompt:
                contents.append({
                    "role": "user",
                    "parts": [{"text": system_prompt}]
                })
                contents.append({
                    "role": "model",
                    "parts": [{"text": "好的，我理解了。"}]
                })
            
            contents.append({
                "role": "user",
                "parts": [{"text": prompt}]
            })
            
            # 设置参数
            model = kwargs.get('model', self.default_model)
            params = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature or self.temperature,
                    "maxOutputTokens": max_tokens or self.max_tokens,
                    "topP": 0.8,
                    "topK": 40
                }
            }
            
            # 构建流式API URL
            url = f"{self.base_url}/models/{model}:streamGenerateContent?key={self.api_key}"
            
            logger.debug(f"Calling Gemini streaming API with model: {model}")
            
            # 流式调用API
            async with self.session.post(url, json=params) as response:
                if response.status == 401:
                    raise AuthenticationError("Invalid Gemini API key")
                elif response.status == 429:
                    raise RateLimitError("Gemini rate limit exceeded")
                elif response.status != 200:
                    error_text = await response.text()
                    raise ModelError(f"Gemini streaming API error {response.status}: {error_text}")
                
                # 处理流式响应
                async for line in response.content:
                    if line:
                        try:
                            chunk_data = json.loads(line.decode('utf-8'))
                            if 'candidates' in chunk_data and chunk_data['candidates']:
                                candidate = chunk_data['candidates'][0]
                                if 'content' in candidate and 'parts' in candidate['content']:
                                    text = candidate['content']['parts'][0]['text']
                                    if text:
                                        yield text
                        except (json.JSONDecodeError, KeyError):
                            continue
                            
        except Exception as e:
            logger.error(f"Gemini streaming error: {e}")
            raise ModelError(f"Gemini streaming failed: {e}")