"""API数据模型定义"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import uuid


class UploadRequest(BaseModel):
    """文档上传请求模型"""
    collection_name: str = Field(
        default="default",
        description="文档集合名称",
        max_length=100
    )
    is_faq: bool = Field(
        default=False,
        description="是否为FAQ文档，如果是则存储到Elasticsearch，否则存储到向量库"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="文档元数据标签，用于过滤和分类"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "collection_name": "company_policies",
                "is_faq": False,
                "metadata": {
                    "department": "HR",
                    "document_type": "policy",
                    "version": "1.0",
                    "tags": ["leave", "vacation", "employee"]
                }
            }
        }


class UploadResponse(BaseModel):
    """文档上传响应模型"""
    success: bool = Field(description="上传是否成功")
    processed_documents: int = Field(description="处理的文档数量")
    document_chunks: int = Field(description="生成的文档块数量")
    collection_name: str = Field(description="文档集合名称")
    is_faq: bool = Field(description="是否为FAQ文档")
    storage_location: str = Field(description="存储位置：elasticsearch 或 vector_store")
    error: Optional[str] = Field(default=None, description="错误信息")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "processed_documents": 3,
                "document_chunks": 45,
                "collection_name": "company_policies",
                "is_faq": False,
                "storage_location": "vector_store"
            }
        }


class AskRequest(BaseModel):
    """问答请求模型"""
    question: str = Field(
        ..., 
        description="用户问题",
        min_length=1,
        max_length=2000
    )
    collection_name: str = Field(
        default="default",
        description="文档集合名称",
        max_length=100
    )
    stream: bool = Field(
        default=False,
        description="是否使用流式响应"
    )
    session_id: Optional[str] = Field(
        default=None,
        description="会话ID，用于多轮对话"
    )
    metadata_filter: Optional[Dict[str, Any]] = Field(
        default=None,
        description="元数据过滤条件，用于文档检索时的过滤"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "question": "公司年假制度是什么？",
                "collection_name": "company_policies",
                "stream": False,
                "metadata_filter": {
                    "department": "HR",
                    "document_type": "policy"
                }
            }
        }


class SourceDocument(BaseModel):
    """来源文档模型"""
    document_id: str = Field(description="文档ID")
    chunk_id: str = Field(description="chunk ID")
    content_preview: str = Field(description="文档内容预览")
    highlighted_content: str = Field(description="高亮标记的内容")
    relevance_score: float = Field(description="相关性分数")
    rank: int = Field(description="排名")
    highlight_positions: List[tuple] = Field(default=[], description="高亮位置标记[(start, end), ...]")


class AskResponse(BaseModel):
    """问答响应模型"""
    answer: str = Field(description="答案内容")
    sources: List[SourceDocument] = Field(description="答案来源")
    confidence: float = Field(
        description="答案置信度",
        ge=0.0,
        le=1.0
    )
    usage: Optional[Dict[str, Any]] = Field(default=None, description="使用统计")
    execution_time: Optional[Dict[str, float]] = Field(default=None, description="执行时间统计")
    error: Optional[str] = Field(default=None, description="错误信息")
    
    class Config:
        schema_extra = {
            "example": {
                "answer": "根据公司制度，员工享有带薪年假。具体天数根据工龄计算：工作满1年不满10年的，年休假5天；已满10年不满20年的，年休假10天；已满20年的，年休假15天。",
                "sources": [
                    {
                        "document_id": "doc_123",
                        "content_preview": "员工年假制度：工作满1年不满10年的...",
                        "relevance_score": 0.85,
                        "rank": 1
                    }
                ],
                "confidence": 0.92,
                "usage": {
                    "prompt_tokens": 150,
                    "completion_tokens": 80,
                    "total_tokens": 230
                }
            }
        }


class StreamAskResponse(BaseModel):
    """流式问答响应模型"""
    stream: bool = Field(default=True, description="标识为流式响应")
    sources: List[SourceDocument] = Field(description="答案来源")
    confidence: float = Field(description="答案置信度")


class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(description="服务状态")
    version: str = Field(description="服务版本")
    timestamp: str = Field(description="时间戳")
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }


class CollectionInfo(BaseModel):
    """集合信息模型"""
    name: str = Field(description="集合名称")
    document_count: int = Field(description="文档数量")
    chunk_count: int = Field(description="块数量")
    created_at: str = Field(description="创建时间")


class CollectionsResponse(BaseModel):
    """集合列表响应模型"""
    collections: List[CollectionInfo] = Field(description="集合列表")
    
    class Config:
        schema_extra = {
            "example": {
                "collections": [
                    {
                        "name": "company_policies",
                        "document_count": 15,
                        "chunk_count": 230,
                        "created_at": "2024-01-01T10:00:00Z"
                    }
                ]
            }
        }


class ErrorDetail(BaseModel):
    """错误详情模型"""
    code: str = Field(description="错误代码")
    message: str = Field(description="错误消息")
    details: Optional[Dict[str, Any]] = Field(default=None, description="详细信息")


class ErrorResponse(BaseModel):
    """通用错误响应模型"""
    error: ErrorDetail
    
    class Config:
        schema_extra = {
            "example": {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "请求参数验证失败",
                    "details": {
                        "field": "question",
                        "reason": "不能为空"
                    }
                }
            }
        }