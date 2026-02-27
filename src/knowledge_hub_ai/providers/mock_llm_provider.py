"""Mock LLM提供者实现 - 用于测试和开发"""

import asyncio
import random
from typing import Dict, List, Optional, AsyncGenerator
import logging

from .base import BaseLLMProvider, LLMResponse, ProviderConfig, ProviderType
from ..utils.exceptions import ModelError
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class MockLLMProvider(BaseLLMProvider):
    """Mock LLM提供者 - 模拟LLM行为用于测试"""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.responses = config.config.get('responses', {})
        self.delay_range = config.config.get('delay_range', [0.1, 0.5])
        
    async def initialize(self) -> None:
        """初始化Mock提供者"""
        # Mock提供者不需要真正的初始化
        self._initialized = True
        logger.info("Mock LLM provider initialized")
    
    async def cleanup(self) -> None:
        """清理资源"""
        self._initialized = False
        logger.info("Mock LLM provider cleaned up")
    
    def get_provider_info(self) -> Dict[str, any]:
        """获取提供者信息"""
        return {
            "provider": "mock",
            "type": "testing",
            "capabilities": ["generate", "chat", "stream"],
            "delay_range": self.delay_range
        }
    
    async def generate(self,
                      prompt: str,
                      system_prompt: Optional[str] = None,
                      temperature: Optional[float] = None,
                      max_tokens: Optional[int] = None,
                      **kwargs) -> LLMResponse:
        """生成文本"""
        await self._simulate_delay()
        
        # 根据提示词内容选择响应
        response_text = self._select_response(prompt)
        model = kwargs.get('model', 'mock-model')
        
        # 模拟token使用情况
        prompt_tokens = len(prompt.split())
        completion_tokens = len(response_text.split())
        total_tokens = prompt_tokens + completion_tokens
        
        usage = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        }
        
        logger.debug(f"Mock generate response: {response_text[:50]}...")
        
        return LLMResponse(
            content=response_text,
            model=model,
            usage=usage,
            finish_reason="stop"
        )
    
    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """聊天对话"""
        await self._simulate_delay()
        
        # 获取最后一条用户消息
        user_message = ""
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                user_message = msg.get('content', '')
                break
        
        response_text = self._select_response(user_message)
        model = kwargs.get('model', 'mock-chat-model')
        
        # 模拟token使用
        total_content = " ".join([msg.get('content', '') for msg in messages])
        prompt_tokens = len(total_content.split())
        completion_tokens = len(response_text.split())
        total_tokens = prompt_tokens + completion_tokens
        
        usage = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        }
        
        logger.debug(f"Mock chat response: {response_text[:50]}...")
        
        return LLMResponse(
            content=response_text,
            model=model,
            usage=usage,
            finish_reason="stop"
        )
    
    async def stream_generate(self,
                            prompt: str,
                            system_prompt: Optional[str] = None,
                            temperature: Optional[float] = None,
                            max_tokens: Optional[int] = None,
                            **kwargs) -> AsyncGenerator[str, None]:
        """流式生成文本"""
        await self._simulate_delay()
        
        response_text = self._select_response(prompt)
        model = kwargs.get('model', 'mock-stream-model')
        
        # 将响应文本分割成小块进行流式输出
        words = response_text.split()
        chunk_size = max(1, len(words) // 5)  # 分成5个块
        
        logger.debug(f"Mock streaming response: {response_text[:50]}...")
        
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            if chunk:
                yield chunk + " "
                # 模拟流式延迟
                await asyncio.sleep(random.uniform(0.05, 0.15))
    
    async def _simulate_delay(self) -> None:
        """模拟API调用延迟"""
        delay = random.uniform(*self.delay_range)
        await asyncio.sleep(delay)
    
    def _select_response(self, prompt: str) -> str:
        """根据提示词选择合适的响应"""
        prompt_lower = prompt.lower()
        
        # 关键词匹配
        if any(keyword in prompt_lower for keyword in ['你好', 'hello', 'hi']):
            return self.responses.get('greeting', '您好！我是企业知识库助手，有什么可以帮助您的吗？')
        
        elif any(keyword in prompt_lower for keyword in ['谢谢', '感谢', 'thank']):
            return '不客气！如果您还有其他问题，随时可以问我。'
        
        elif any(keyword in prompt_lower for keyword in ['再见', 'bye', '拜拜']):
            return '再见！期待下次为您服务。'
        
        elif '年假' in prompt_lower or '假期' in prompt_lower:
            return '根据公司制度，员工享有带薪年假。具体天数根据工龄计算：工作满1年不满10年的，年休假5天；已满10年不满20年的，年休假10天；已满20年的，年休假15天。'
        
        elif '加班' in prompt_lower or 'overtime' in prompt_lower:
            return '公司实行标准工时制度，每日工作8小时，每周工作40小时。因工作需要延长工作时间的，按国家规定支付加班费：工作日加班按150%支付，休息日加班按200%支付，法定节假日加班按300%支付。'
        
        elif '报销' in prompt_lower or '费用' in prompt_lower:
            return '员工因公产生的合理费用可以申请报销。需要提供正规发票和相关证明材料，在费用发生后30日内提交报销申请。具体报销标准和流程请参考《费用报销管理办法》。'
        
        elif '考勤' in prompt_lower or '打卡' in prompt_lower:
            return '公司实行打卡考勤制度，工作日上午9:00前打卡上班，下午18:00后打卡下班。迟到、早退、旷工将按相关规定处理。特殊情况需要请假的，应提前办理请假手续。'
        
        elif '培训' in prompt_lower or '学习' in prompt_lower:
            return '公司重视员工职业发展，定期组织各类培训活动。包括新员工入职培训、岗位技能培训、管理能力提升培训等。员工也可以申请参加外部培训，经批准后公司可给予一定资助。'
        
        else:
            # 默认响应
            return self.responses.get('fallback', '我已经收到您的问题。基于企业知识库的内容，我为您提供相关信息。如果您需要更详细的解答，请提供更多具体信息。')

# 注册提供者
from .base import ProviderFactory
ProviderFactory.register("mock", MockLLMProvider)