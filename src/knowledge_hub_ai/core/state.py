"""LangGraph工作流状态定义"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class WorkflowState(Enum):
    """工作流状态枚举"""
    START = "start"
    QUESTION_CLASSIFIED = "question_classified"
    DOCUMENT_PARSED = "document_parsed"
    RETRIEVED = "retrieved"
    FILTERED = "filtered"
    ANSWERED = "answered"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class RAGState:
    """RAG工作流状态数据类"""
    
    # 输入数据
    question: str = ""
    collection_name: str = ""
    uploaded_files: List[str] = field(default_factory=list)
    
    # 分类结果
    classification: str = ""  # simple or complex
    target_model: str = ""    # flash or max
    target_provider: str = "" # qwen, gemini, claude, mock
    classification_confidence: float = 0.0
    
    # 文档处理结果
    parsed_documents: List[Dict[str, Any]] = field(default_factory=list)
    document_chunks: List[Dict[str, Any]] = field(default_factory=list)
    faq_pairs: List[Dict[str, Any]] = field(default_factory=list)  # FAQ问答对
    is_faq: bool = False  # 是否为FAQ文档
    
    # 检索结果
    retrieved_documents: List[Dict[str, Any]] = field(default_factory=list)
    retrieval_scores: List[float] = field(default_factory=list)
    retrieval_distances: List[float] = field(default_factory=list)
    
    # 过滤结果
    filtered_documents: List[Dict[str, Any]] = field(default_factory=list)
    relevance_scores: List[float] = field(default_factory=list)
    filter_stats: Dict[str, Any] = field(default_factory=dict)
    
    # 重排序结果
    reranked_documents: List[Dict[str, Any]] = field(default_factory=list)
    rerank_scores: List[float] = field(default_factory=list)
    
    # 答案生成
    answer: str = ""
    answer_sources: List[Dict[str, Any]] = field(default_factory=list)
    answer_confidence: float = 0.0
    usage_stats: Dict[str, Any] = field(default_factory=dict)
    
    # 流式响应
    stream_response: bool = False
    stream_generator: Optional[Any] = None
    
    # 多轮对话
    conversation_history: List[Dict[str, str]] = field(default_factory=list)
    session_id: str = ""
    
    # 错误处理
    error: Optional[str] = None
    error_details: Dict[str, Any] = field(default_factory=dict)
    
    # 监控信息
    execution_time: Dict[str, float] = field(default_factory=dict)
    node_timestamps: Dict[str, float] = field(default_factory=dict)
    
    # 配置信息
    config: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，处理numpy类型"""
        import numpy as np
        
        def convert_numpy(obj):
            """递归转换numpy类型为Python原生类型"""
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, dict):
                return {k: convert_numpy(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_numpy(item) for item in obj]
            else:
                return obj
        
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, Enum):
                result[key] = value.value
            elif hasattr(value, 'to_dict'):
                result[key] = value.to_dict()
            else:
                result[key] = convert_numpy(value)
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RAGState':
        """从字典创建实例"""
        # 只传递RAGState类定义中存在的字段
        valid_fields = {field.name for field in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered_data)