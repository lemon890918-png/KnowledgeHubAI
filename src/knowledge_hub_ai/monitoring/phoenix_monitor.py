"""Phoenix监控集成"""

import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json

try:
    import phoenix as px
    from phoenix.trace import Span, SpanKind, SpanStatusCode
    from phoenix.trace.dsl import SpanQuery
    PHOENIX_AVAILABLE = True
except ImportError:
    PHOENIX_AVAILABLE = False
    logging.warning("Phoenix not available, monitoring will be disabled")

from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class PhoenixMonitor:
    """Phoenix监控集成类"""
    
    def __init__(self):
        self.settings = get_settings()
        self.phoenix_config = self.settings.monitoring.phoenix
        self.enabled = self.phoenix_config.get('enabled', True) and PHOENIX_AVAILABLE
        self.project_name = self.phoenix_config.get('project_name', 'knowledge-hub-ai')
        self.endpoint = self.phoenix_config.get('endpoint', 'http://localhost:6006')
        self._session = None
        
    async def initialize(self) -> None:
        """初始化Phoenix监控"""
        if not self.enabled:
            logger.info("Phoenix monitoring is disabled")
            return
            
        try:
            # 启动Phoenix会话
            self._session = px.launch_app(port=6006)
            logger.info(f"Phoenix monitoring initialized on {self.endpoint}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Phoenix monitoring: {e}")
            self.enabled = False
    
    async def cleanup(self) -> None:
        """清理监控资源"""
        if self._session:
            try:
                # Phoenix会自动清理，这里只是记录日志
                logger.info("Phoenix monitoring cleaned up")
            except Exception as e:
                logger.error(f"Error cleaning up Phoenix monitoring: {e}")
    
    def trace_rag_pipeline(self, 
                          question: str,
                          collection_name: str,
                          trace_id: Optional[str] = None) -> Optional[Span]:
        """跟踪RAG流水线"""
        if not self.enabled:
            return None
            
        try:
            span = Span(
                name="rag_pipeline",
                kind=SpanKind.CHAIN,
                trace_id=trace_id,
                attributes={
                    "question": question,
                    "collection_name": collection_name,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            return span
        except Exception as e:
            logger.warning(f"Failed to create RAG pipeline trace: {e}")
            return None
    
    def trace_node_execution(self, 
                           node_name: str,
                           parent_span: Optional[Span] = None,
                           **attributes) -> Optional[Span]:
        """跟踪节点执行"""
        if not self.enabled or not parent_span:
            return None
            
        try:
            span = Span(
                name=f"node_{node_name}",
                kind=SpanKind.TOOL,
                parent_id=parent_span.context.span_id if parent_span else None,
                attributes={
                    "node_name": node_name,
                    "execution_time": datetime.utcnow().isoformat(),
                    **attributes
                }
            )
            return span
        except Exception as e:
            logger.warning(f"Failed to create node execution trace: {e}")
            return None
    
    def record_llm_call(self, 
                       model_name: str,
                       prompt: str,
                       response: str,
                       usage: Dict[str, Any],
                       parent_span: Optional[Span] = None) -> Optional[Span]:
        """记录LLM调用"""
        if not self.enabled:
            return None
            
        try:
            span = Span(
                name=f"llm_{model_name}",
                kind=SpanKind.LLM,
                parent_id=parent_span.context.span_id if parent_span else None,
                attributes={
                    "model_name": model_name,
                    "prompt": prompt[:500] + "..." if len(prompt) > 500 else prompt,
                    "response_length": len(response),
                    "prompt_tokens": usage.get('prompt_tokens', 0),
                    "completion_tokens": usage.get('completion_tokens', 0),
                    "total_tokens": usage.get('total_tokens', 0)
                }
            )
            return span
        except Exception as e:
            logger.warning(f"Failed to record LLM call: {e}")
            return None
    
    def record_embedding_call(self,
                            model_name: str,
                            input_text: str,
                            dimensions: int,
                            parent_span: Optional[Span] = None) -> Optional[Span]:
        """记录Embedding调用"""
        if not self.enabled:
            return None
            
        try:
            span = Span(
                name=f"embedding_{model_name}",
                kind=SpanKind.EMBEDDING,
                parent_id=parent_span.context.span_id if parent_span else None,
                attributes={
                    "model_name": model_name,
                    "input_length": len(input_text),
                    "dimensions": dimensions
                }
            )
            return span
        except Exception as e:
            logger.warning(f"Failed to record embedding call: {e}")
            return None
    
    def record_search_operation(self,
                              collection_name: str,
                              query_length: int,
                              results_count: int,
                              parent_span: Optional[Span] = None) -> Optional[Span]:
        """记录搜索操作"""
        if not self.enabled:
            return None
            
        try:
            span = Span(
                name="vector_search",
                kind=SpanKind.RETRIEVER,
                parent_id=parent_span.context.span_id if parent_span else None,
                attributes={
                    "collection_name": collection_name,
                    "query_length": query_length,
                    "results_count": results_count
                }
            )
            return span
        except Exception as e:
            logger.warning(f"Failed to record search operation: {e}")
            return None
    
    def record_error(self, 
                    error_message: str,
                    error_type: str,
                    parent_span: Optional[Span] = None) -> None:
        """记录错误"""
        if not self.enabled or not parent_span:
            return
            
        try:
            parent_span.set_status(SpanStatusCode.ERROR)
            parent_span.attributes["error.message"] = error_message
            parent_span.attributes["error.type"] = error_type
        except Exception as e:
            logger.warning(f"Failed to record error: {e}")
    
    def get_traces(self, limit: int = 100) -> list:
        """获取跟踪记录"""
        if not self.enabled:
            return []
            
        try:
            # 查询跟踪数据
            query = SpanQuery().limit(limit)
            traces = px.get_spans(query)
            return traces
        except Exception as e:
            logger.error(f"Failed to get traces: {e}")
            return []


# 全局实例
phoenix_monitor = PhoenixMonitor()


def get_phoenix_monitor() -> PhoenixMonitor:
    """获取全局Phoenix监控实例"""
    return phoenix_monitor