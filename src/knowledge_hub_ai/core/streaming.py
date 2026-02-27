"""SSE流式响应支持"""

from typing import AsyncGenerator, Dict, Any
import json
import logging

logger = logging.getLogger(__name__)


class SSEEvent:
    """SSE事件类"""
    
    def __init__(self, event_type: str, data: Any, retry: int = None):
        self.event_type = event_type
        self.data = data
        self.retry = retry
    
    def to_sse_format(self) -> str:
        """转换为SSE格式"""
        lines = []
        
        if self.event_type:
            lines.append(f"event: {self.event_type}")
        
        # 序列化数据
        if isinstance(self.data, str):
            data_str = self.data
        else:
            data_str = json.dumps(self.data, ensure_ascii=False)
        
        # 按行分割数据
        for line in data_str.split('\n'):
            lines.append(f"data: {line}")
        
        if self.retry is not None:
            lines.append(f"retry: {self.retry}")
        
        lines.append("")  # 空行结束事件
        return "\n".join(lines)


class StreamResponse:
    """流式响应包装器"""
    
    def __init__(self, generator: AsyncGenerator[str, None]):
        self.generator = generator
    
    async def __aiter__(self):
        """异步迭代器"""
        async for chunk in self.generator:
            yield chunk
    
    async def to_sse_events(self) -> AsyncGenerator[SSEEvent, None]:
        """转换为SSE事件流"""
        try:
            async for chunk in self.generator:
                if chunk:
                    yield SSEEvent(
                        event_type="message",
                        data={"content": chunk}
                    )
        except Exception as e:
            logger.error(f"Error in SSE stream: {e}")
            yield SSEEvent(
                event_type="error",
                data={"error": str(e)}
            )


class StreamingManager:
    """流式管理器"""
    
    @staticmethod
    async def create_answer_stream(knowledge_hub, 
                                 question: str, 
                                 collection_name: str,
                                 session_id: str = None) -> AsyncGenerator[str, None]:
        """创建答案流"""
        try:
            # 执行问答并获取流式响应
            result = await knowledge_hub.ask(
                question=question,
                collection_name=collection_name,
                stream=True,
                session_id=session_id
            )
            
            if 'error' in result:
                yield f"Error: {result['error']}"
                return
            
            if result.get('stream') and result.get('generator'):
                # 处理真正的流式响应
                async for chunk in result['generator']:
                    yield chunk
            else:
                # 处理非流式响应
                answer = result.get('answer', '')
                # 将答案分块发送
                words = answer.split()
                chunk_size = max(1, len(words) // 10)  # 分成10块
                
                for i in range(0, len(words), chunk_size):
                    chunk = " ".join(words[i:i + chunk_size])
                    if chunk:
                        yield chunk + " "
                        # 添加小延迟以模拟流式效果
                        import asyncio
                        await asyncio.sleep(0.05)
            
            # 发送最终结果标记
            final_data = {
                "type": "final_result",
                "sources": result.get('sources', []),
                "confidence": result.get('confidence', 0.0),
                "usage": result.get('usage', {})
            }
            yield f"[FINAL]{json.dumps(final_data, ensure_ascii=False)}"
            
        except Exception as e:
            logger.error(f"Error in answer stream: {e}")
            yield f"Error: {str(e)}"
    
    @staticmethod
    async def create_sse_response(generator: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
        """创建SSE响应流"""
        try:
            async for chunk in generator:
                if chunk.startswith("[FINAL]"):
                    # 最终结果
                    data = chunk[7:]  # 移除[FINAL]前缀
                    event = SSEEvent(
                        event_type="final_result",
                        data=json.loads(data)
                    )
                    yield event.to_sse_format()
                elif chunk.startswith("Error:"):
                    # 错误信息
                    event = SSEEvent(
                        event_type="error",
                        data={"message": chunk}
                    )
                    yield event.to_sse_format()
                else:
                    # 普通消息块
                    event = SSEEvent(
                        event_type="answer_chunk",
                        data={"content": chunk}
                    )
                    yield event.to_sse_format()
            
            # 发送结束事件
            yield SSEEvent(event_type="end", data="").to_sse_format()
            
        except Exception as e:
            logger.error(f"Error in SSE response: {e}")
            error_event = SSEEvent(
                event_type="error",
                data={"message": f"Stream error: {str(e)}"}
            )
            yield error_event.to_sse_format()


# 便捷函数
async def stream_answer(knowledge_hub, 
                       question: str, 
                       collection_name: str,
                       session_id: str = None) -> AsyncGenerator[str, None]:
    """便捷函数：流式回答"""
    manager = StreamingManager()
    async for chunk in manager.create_answer_stream(
        knowledge_hub, question, collection_name, session_id
    ):
        yield chunk


async def stream_sse_response(generator: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
    """便捷函数：SSE响应流"""
    manager = StreamingManager()
    async for chunk in manager.create_sse_response(generator):
        yield chunk