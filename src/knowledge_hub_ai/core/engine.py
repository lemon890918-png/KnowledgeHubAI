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
            
            # 运行工作流 - 使用序列化方式避免并发更新问题
            # 过滤掉RAGState不接受的字段
            valid_fields = {field.name for field in RAGState.__dataclass_fields__.values()}
            filtered_initial_state = {k: v for k, v in initial_state.items() if k in valid_fields}
            
            # 创建初始状态对象
            state_obj = RAGState(**filtered_initial_state)
            
            # 编译工作流
            app = self.workflow.workflow.compile(checkpointer=self.workflow.checkpointer)
            
            # 添加必要的配置键以满足checkpointer要求
            config = {
                "configurable": {
                    "thread_id": "ask_thread",
                    "checkpoint_ns": "qa_workflow",
                    "checkpoint_id": None
                }
            }
            
            # 运行工作流
            final_state_dict = await app.ainvoke(state_obj.to_dict(), config=config)
            final_state = RAGState.from_dict(final_state_dict)
            
            # 处理流式响应
            if stream and final_state.stream_generator:
                def safe_float(x): return float(x) if hasattr(x, "__float__") else x
            return {
                    "stream": True,
                    "generator": final_state.stream_generator,
                    "sources": final_state.answer_sources,
                    "confidence": float(final_state.answer_confidence) if hasattr(final_state.answer_confidence, "__float__") else final_state.answer_confidence
                }
            
            # 返回普通响应
            def safe_float(x): return float(x) if hasattr(x, "__float__") else x
            return {
                "answer": final_state.answer,
                "sources": final_state.answer_sources,
                "confidence": float(final_state.answer_confidence) if hasattr(final_state.answer_confidence, "__float__") else final_state.answer_confidence,
                "usage": {k: safe_float(v) for k, v in final_state.usage_stats.items()} if final_state.usage_stats else {},
                "execution_time": final_state.node_timestamps
            }
            
        except Exception as e:
            logger.error(f"Error in ask operation: {e}")
            def safe_float(x): return float(x) if hasattr(x, "__float__") else x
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
            
            # 运行文档处理工作流 - 使用序列化方式避免并发更新问题
            # 过滤掉RAGState不接受的字段
            valid_fields = {field.name for field in RAGState.__dataclass_fields__.values()}
            filtered_initial_state = {k: v for k, v in initial_state.items() if k in valid_fields}
            
            # 创建初始状态对象
            state_obj = RAGState(**filtered_initial_state)
            
            # 编译工作流
            app = self.workflow.workflow.compile(checkpointer=self.workflow.checkpointer)
            
            # 添加必要的配置键以满足checkpointer要求
            config = {
                "configurable": {
                    "thread_id": "upload_thread",
                    "checkpoint_ns": "document_upload",
                    "checkpoint_id": None
                }
            }
            
            # 运行工作流
            final_state_dict = await app.ainvoke(state_obj.to_dict(), config=config)
            final_state = RAGState.from_dict(final_state_dict)
            
            if final_state.error:
                def safe_float(x): return float(x) if hasattr(x, "__float__") else x
            return {
                    "success": False,
                    "error": final_state.error,
                    "processed_documents": len(final_state.parsed_documents)
                }
            
            def safe_float(x): return float(x) if hasattr(x, "__float__") else x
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
            def safe_float(x): return float(x) if hasattr(x, "__float__") else x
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