"""异常定义模块"""

from typing import Optional


class KnowledgeHubAIException(Exception):
    """基础异常类"""
    def __init__(self, message: str, error_code: Optional[str] = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class ConfigurationError(KnowledgeHubAIException):
    """配置错误"""
    pass


class ProviderInitializationError(KnowledgeHubAIException):
    """提供者初始化错误"""
    pass


class ProviderNotFoundError(KnowledgeHubAIException):
    """提供者未找到错误"""
    pass


class ModelError(KnowledgeHubAIException):
    """模型相关错误"""
    pass


class EmbeddingError(ModelError):
    """Embedding错误"""
    pass


class RerankError(ModelError):
    """重排序错误"""
    pass


class VectorStoreError(KnowledgeHubAIException):
    """向量存储错误"""
    pass


class DocumentProcessingError(KnowledgeHubAIException):
    """文档处理错误"""
    pass


class QAPipelineError(KnowledgeHubAIException):
    """问答流程错误"""
    pass


class ValidationError(KnowledgeHubAIException):
    """验证错误"""
    pass


class AuthenticationError(KnowledgeHubAIException):
    """认证错误"""
    pass


class AuthorizationError(KnowledgeHubAIException):
    """授权错误"""
    pass


class RateLimitError(KnowledgeHubAIException):
    """速率限制错误"""
    pass


class TimeoutError(KnowledgeHubAIException):
    """超时错误"""
    pass


class NetworkError(KnowledgeHubAIException):
    """网络错误"""
    pass