"""抽象基类定义模块"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from enum import Enum


class ProviderType(Enum):
    """提供者类型枚举"""
    LLM = "llm"
    EMBEDDING = "embedding"
    RERANK = "rerank"
    VECTOR_STORE = "vector_store"


@dataclass
class ProviderConfig:
    """提供者配置基类"""
    provider_name: str
    provider_type: ProviderType
    config: Dict[str, Any]


class BaseProvider(ABC):
    """所有提供者的抽象基类"""
    
    def __init__(self, config: ProviderConfig):
        self.config = config
        self._initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """初始化提供者"""
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """清理资源"""
        pass
    
    @property
    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        return self._initialized
    
    @abstractmethod
    def get_provider_info(self) -> Dict[str, Any]:
        """获取提供者信息"""
        pass


@dataclass
class LLMResponse:
    """LLM响应数据类"""
    content: str
    model: str
    usage: Optional[Dict[str, int]] = None
    finish_reason: Optional[str] = None
    extra_info: Optional[Dict[str, Any]] = None


class BaseLLMProvider(BaseProvider):
    """LLM提供者抽象基类"""
    
    @abstractmethod
    async def generate(self, 
                      prompt: str,
                      system_prompt: Optional[str] = None,
                      temperature: Optional[float] = None,
                      max_tokens: Optional[int] = None,
                      **kwargs) -> LLMResponse:
        """生成文本
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            LLMResponse对象
        """
        pass
    
    @abstractmethod
    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """聊天对话
        
        Args:
            messages: 消息列表 [{'role': 'user', 'content': 'xxx'}, ...]
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            LLMResponse对象
        """
        pass
    
    @abstractmethod
    async def stream_generate(self,
                            prompt: str,
                            system_prompt: Optional[str] = None,
                            temperature: Optional[float] = None,
                            max_tokens: Optional[int] = None,
                            **kwargs):
        """流式生成文本
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Yields:
            生成的文本片段
        """
        pass


@dataclass
class EmbeddingResult:
    """Embedding结果数据类"""
    embeddings: List[List[float]]
    texts: List[str]
    model: str
    dimensions: int
    usage: Optional[Dict[str, int]] = None


class BaseEmbeddingProvider(BaseProvider):
    """Embedding提供者抽象基类"""
    
    @abstractmethod
    async def embed_text(self, text: str, **kwargs) -> List[float]:
        """对单个文本进行向量化
        
        Args:
            text: 输入文本
            **kwargs: 其他参数
            
        Returns:
            向量表示
        """
        pass
    
    @abstractmethod
    async def embed_batch(self, texts: List[str], **kwargs) -> EmbeddingResult:
        """批量向量化文本
        
        Args:
            texts: 文本列表
            **kwargs: 其他参数
            
        Returns:
            EmbeddingResult对象
        """
        pass
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """获取向量维度"""
        pass


@dataclass
class RerankResult:
    """重排序结果数据类"""
    query: str
    documents: List[str]
    scores: List[float]
    indices: List[int]
    model: str


class BaseRerankProvider(BaseProvider):
    """重排序提供者抽象基类"""
    
    @abstractmethod
    async def rerank(self,
                    query: str,
                    documents: List[str],
                    top_k: Optional[int] = None,
                    **kwargs) -> RerankResult:
        """对文档进行重排序
        
        Args:
            query: 查询文本
            documents: 待排序文档列表
            top_k: 返回前k个结果
            **kwargs: 其他参数
            
        Returns:
            RerankResult对象
        """
        pass


@dataclass
class VectorDocument:
    """向量文档数据类"""
    id: str
    content: str
    embedding: List[float]
    metadata: Dict[str, Any]
    collection: str


@dataclass
class SearchResult:
    """搜索结果数据类"""
    documents: List[VectorDocument]
    scores: List[float]
    distances: List[float]


class BaseVectorStore(BaseProvider):
    """向量存储抽象基类"""
    
    @abstractmethod
    async def create_collection(self, collection_name: str, **kwargs) -> None:
        """创建集合
        
        Args:
            collection_name: 集合名称
            **kwargs: 其他参数
        """
        pass
    
    @abstractmethod
    async def delete_collection(self, collection_name: str) -> None:
        """删除集合
        
        Args:
            collection_name: 集合名称
        """
        pass
    
    @abstractmethod
    async def add_documents(self,
                          documents: List[VectorDocument],
                          collection_name: str,
                          **kwargs) -> List[str]:
        """添加文档
        
        Args:
            documents: 文档列表
            collection_name: 集合名称
            **kwargs: 其他参数
            
        Returns:
            添加成功的文档ID列表
        """
        pass
    
    @abstractmethod
    async def search(self,
                   query_embedding: List[float],
                   collection_name: str,
                   top_k: int = 5,
                   **kwargs) -> SearchResult:
        """向量搜索
        
        Args:
            query_embedding: 查询向量
            collection_name: 集合名称
            top_k: 返回top-k结果
            **kwargs: 其他参数
            
        Returns:
            SearchResult对象
        """
        pass
    
    @abstractmethod
    async def delete_documents(self,
                             document_ids: List[str],
                             collection_name: str) -> int:
        """删除文档
        
        Args:
            document_ids: 文档ID列表
            collection_name: 集合名称
            
        Returns:
            删除的文档数量
        """
        pass
    
    @abstractmethod
    async def get_document(self, document_id: str, collection_name: str) -> Optional[VectorDocument]:
        """获取单个文档
        
        Args:
            document_id: 文档ID
            collection_name: 集合名称
            
        Returns:
            VectorDocument对象或None
        """
        pass


class ProviderFactory:
    """提供者工厂类"""
    
    _providers: Dict[str, type] = {}
    
    @classmethod
    def register(cls, name: str, provider_class: type):
        """注册提供者类"""
        cls._providers[name] = provider_class
    
    @classmethod
    def create(cls, name: str, config: ProviderConfig) -> BaseProvider:
        """创建提供者实例"""
        if name not in cls._providers:
            raise ValueError(f"Unknown provider: {name}")
        
        provider_class = cls._providers[name]
        return provider_class(config)
    
    @classmethod
    def get_available_providers(cls) -> List[str]:
        """获取可用的提供者列表"""
        return list(cls._providers.keys())