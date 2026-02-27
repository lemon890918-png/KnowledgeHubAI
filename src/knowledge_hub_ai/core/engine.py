"""知识库问答系统主类"""

from typing import Dict, Any, Optional, AsyncGenerator
import asyncio
import logging

from .workflow import RAGWorkflow, RAGState
from ..config.settings import get_settings
from ..config.logging_config import setup_logging

logger = logging.getLogger(__name__)


class KnowledgeHubAI:
    """企业知识库问答系统主类"""
    
    def __init__(self):
        self.settings = get_settings()
        self.workflow = RAGWorkflow()
        self._initialized = False
    
    async def initialize(self) -> None:
        """初始化系统"""
        if self._initialized:
            return
        
        try:
            # 设置日志
            setup_logging()
            
            # 初始化各个组件
            logger.info("Initializing KnowledgeHubAI system...")
            
            self._initialized = True
            logger.info("KnowledgeHubAI system initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize KnowledgeHubAI: {e}")
            raise
    
    async def cleanup(self) -> None:
        """清理系统资源"""
        if not self._initialized:
            return
        
        try:
            logger.info("Cleaning up KnowledgeHubAI system...")
            self._initialized = False
            logger.info("KnowledgeHubAI system cleaned up")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    async def ask(self, 
                 question: str, 
                 collection_name: str = "default",
                 stream: bool = False,
                 **kwargs) -> Dict[str, Any]:
        """问答接口"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 构建初始状态
            initial_state = {
                "question": question,
                "collection_name": collection_name,
                "stream_response": stream,
                **kwargs
            }
            
            # 运行工作流
            final_state = await self.workflow.run(initial_state)
            
            # 处理流式响应
            if stream and final_state.stream_generator:
                return {
                    "stream": True,
                    "generator": final_state.stream_generator,
                    "sources": final_state.answer_sources,
                    "confidence": final_state.answer_confidence
                }
            
            # 返回普通响应
            return {
                "answer": final_state.answer,
                "sources": final_state.answer_sources,
                "confidence": final_state.answer_confidence,
                "usage": final_state.usage_stats,
                "execution_time": final_state.node_timestamps
            }
            
        except Exception as e:
            logger.error(f"Error in ask operation: {e}")
            return {
                "error": str(e),
                "answer": "抱歉，处理您的问题时出现了错误。",
                "sources": [],
                "confidence": 0.0
            }
    
    async def upload_documents(self, 
                              file_paths: list, 
                              collection_name: str = "default",
                              is_faq: bool = False,
                              metadata: Optional[Dict[str, Any]] = None,
                              **kwargs) -> Dict[str, Any]:
        """文档上传接口"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 构建状态
            initial_state = {
                "uploaded_files": file_paths,
                "collection_name": collection_name,
                "question": "",  # 空问题，只执行文档处理流程
                "is_faq": is_faq,  # FAQ标识
                "metadata": metadata or {},  # 元数据标签
                **kwargs
            }
            
            # 运行文档处理工作流
            final_state = await self.workflow.run(initial_state)
            
            if final_state.error:
                return {
                    "success": False,
                    "error": final_state.error,
                    "processed_documents": len(final_state.parsed_documents)
                }
            
            return {
                "success": True,
                "processed_documents": len(final_state.parsed_documents),
                "document_chunks": len(final_state.document_chunks),
                "collection_name": collection_name,
                "is_faq": is_faq,
                "storage_location": "elasticsearch" if is_faq else "vector_store",
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"Error in document upload: {e}")
            return {
                "success": False,
                "error": str(e),
                "processed_documents": 0
            }

# 全局实例
knowledge_hub_ai = KnowledgeHubAI()


def get_knowledge_hub_ai() -> KnowledgeHubAI:
    """获取全局知识库实例"""
    return knowledge_hub_ai