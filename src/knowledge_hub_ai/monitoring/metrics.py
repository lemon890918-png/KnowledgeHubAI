"""Prometheus指标收集"""

from typing import Dict, Any
import logging
from prometheus_client import Counter, Histogram, Gauge, Summary
import time

logger = logging.getLogger(__name__)


class MetricsCollector:
    """指标收集器"""
    
    def __init__(self):
        # 请求计数器
        self.requests_total = Counter(
            'knowledge_hub_requests_total',
            'Total number of requests',
            ['endpoint', 'method', 'status']
        )
        
        # 响应时间直方图
        self.request_duration = Histogram(
            'knowledge_hub_request_duration_seconds',
            'Request duration in seconds',
            ['endpoint', 'method'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
        )
        
        # 文档处理指标
        self.documents_processed = Counter(
            'knowledge_hub_documents_processed_total',
            'Total number of documents processed',
            ['file_type']
        )
        
        self.document_chunks_created = Counter(
            'knowledge_hub_document_chunks_created_total',
            'Total number of document chunks created'
        )
        
        # 问答指标
        self.questions_asked = Counter(
            'knowledge_hub_questions_asked_total',
            'Total number of questions asked',
            ['classification']
        )
        
        self.answers_generated = Counter(
            'knowledge_hub_answers_generated_total',
            'Total number of answers generated'
        )
        
        self.answer_confidence = Histogram(
            'knowledge_hub_answer_confidence',
            'Distribution of answer confidence scores',
            buckets=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
        )
        
        # 模型使用指标
        self.llm_calls = Counter(
            'knowledge_hub_llm_calls_total',
            'Total number of LLM calls',
            ['model', 'provider']
        )
        
        self.embedding_calls = Counter(
            'knowledge_hub_embedding_calls_total',
            'Total number of embedding calls',
            ['model', 'provider']
        )
        
        self.tokens_used = Counter(
            'knowledge_hub_tokens_used_total',
            'Total number of tokens used',
            ['model', 'type']  # type: prompt, completion, total
        )
        
        # 搜索指标
        self.search_operations = Counter(
            'knowledge_hub_search_operations_total',
            'Total number of search operations',
            ['collection']
        )
        
        self.search_results_returned = Histogram(
            'knowledge_hub_search_results_returned',
            'Number of search results returned',
            buckets=[0, 1, 3, 5, 10, 20, 50]
        )
        
        # 错误指标
        self.errors_total = Counter(
            'knowledge_hub_errors_total',
            'Total number of errors',
            ['error_type', 'component']
        )
        
        # 系统指标
        self.active_connections = Gauge(
            'knowledge_hub_active_connections',
            'Number of active connections'
        )
        
        self.system_health = Gauge(
            'knowledge_hub_system_health',
            'System health status (1=healthy, 0=unhealthy)'
        )
        
        self.start_time = time.time()
        self.system_health.set(1)  # 默认健康
    
    def record_request(self, endpoint: str, method: str, status: int, duration: float):
        """记录请求指标"""
        try:
            self.requests_total.labels(endpoint=endpoint, method=method, status=status).inc()
            self.request_duration.labels(endpoint=endpoint, method=method).observe(duration)
        except Exception as e:
            logger.warning(f"Failed to record request metrics: {e}")
    
    def record_document_processing(self, file_type: str, chunks_count: int):
        """记录文档处理指标"""
        try:
            self.documents_processed.labels(file_type=file_type).inc()
            self.document_chunks_created.inc(chunks_count)
        except Exception as e:
            logger.warning(f"Failed to record document processing metrics: {e}")
    
    def record_question(self, classification: str):
        """记录问题指标"""
        try:
            self.questions_asked.labels(classification=classification).inc()
        except Exception as e:
            logger.warning(f"Failed to record question metrics: {e}")
    
    def record_answer(self, confidence: float):
        """记录答案指标"""
        try:
            self.answers_generated.inc()
            self.answer_confidence.observe(confidence)
        except Exception as e:
            logger.warning(f"Failed to record answer metrics: {e}")
    
    def record_llm_usage(self, model: str, provider: str, usage: Dict[str, int]):
        """记录LLM使用指标"""
        try:
            self.llm_calls.labels(model=model, provider=provider).inc()
            
            if 'prompt_tokens' in usage:
                self.tokens_used.labels(model=model, type='prompt').inc(usage['prompt_tokens'])
            
            if 'completion_tokens' in usage:
                self.tokens_used.labels(model=model, type='completion').inc(usage['completion_tokens'])
            
            if 'total_tokens' in usage:
                self.tokens_used.labels(model=model, type='total').inc(usage['total_tokens'])
                
        except Exception as e:
            logger.warning(f"Failed to record LLM usage metrics: {e}")
    
    def record_embedding_usage(self, model: str, provider: str):
        """记录Embedding使用指标"""
        try:
            self.embedding_calls.labels(model=model, provider=provider).inc()
        except Exception as e:
            logger.warning(f"Failed to record embedding usage metrics: {e}")
    
    def record_search(self, collection: str, results_count: int):
        """记录搜索指标"""
        try:
            self.search_operations.labels(collection=collection).inc()
            self.search_results_returned.observe(results_count)
        except Exception as e:
            logger.warning(f"Failed to record search metrics: {e}")
    
    def record_error(self, error_type: str, component: str):
        """记录错误指标"""
        try:
            self.errors_total.labels(error_type=error_type, component=component).inc()
        except Exception as e:
            logger.warning(f"Failed to record error metrics: {e}")
    
    def increment_connections(self):
        """增加连接数"""
        try:
            self.active_connections.inc()
        except Exception as e:
            logger.warning(f"Failed to increment connections: {e}")
    
    def decrement_connections(self):
        """减少连接数"""
        try:
            self.active_connections.dec()
        except Exception as e:
            logger.warning(f"Failed to decrement connections: {e}")
    
    def set_health_status(self, healthy: bool):
        """设置健康状态"""
        try:
            self.system_health.set(1 if healthy else 0)
        except Exception as e:
            logger.warning(f"Failed to set health status: {e}")
    
    def get_uptime(self) -> float:
        """获取系统运行时间"""
        return time.time() - self.start_time


# 全局实例
metrics_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """获取全局指标收集器实例"""
    return metrics_collector