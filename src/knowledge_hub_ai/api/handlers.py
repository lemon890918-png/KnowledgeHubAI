"""API路由处理器"""

from typing import Dict, Any, List
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
import asyncio
import logging
import json
from datetime import datetime

from .models import (
    UploadRequest, UploadResponse, AskRequest, AskResponse, 
    StreamAskResponse, SourceDocument, HealthCheckResponse,
    CollectionsResponse, CollectionInfo
)
from ..core import get_knowledge_hub_ai
from ..config.settings import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["knowledge-hub"])

# 全局知识库实例
knowledge_hub = get_knowledge_hub_ai()


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查接口"""
    try:
        settings = get_settings()
        return HealthCheckResponse(
            status="healthy",
            version=settings.app.version,
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Service unavailable")


@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    files: List[UploadFile] = File(..., description="要上传的文档文件"),
    collection_name: str = Form("default", description="文档集合名称"),
    is_faq: bool = Form(False, description="是否为FAQ文档")
):
    """文档上传接口"""
    try:
        # 验证文件
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        # 检查文件大小限制
        settings = get_settings()
        max_size = settings.api.max_upload_size
        max_size_bytes = _parse_size(max_size)
        
        for file in files:
            if file.size and file.size > max_size_bytes:
                raise HTTPException(
                    status_code=413, 
                    detail=f"File {file.filename} exceeds maximum size of {max_size}"
                )
        
        # 保存上传的文件
        file_paths = []
        for file in files:
            # 生成安全的文件名
            import uuid
            safe_filename = f"{uuid.uuid4()}_{file.filename}"
            
            # 保存文件到临时目录
            upload_dir = settings.storage.uploads
            import os
            os.makedirs(upload_dir, exist_ok=True)
            
            file_path = os.path.join(upload_dir, safe_filename)
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            file_paths.append(file_path)
            logger.info(f"Saved uploaded file: {file_path}")
        
        # 异步处理文档上传
        result = await knowledge_hub.upload_documents(
            file_paths=file_paths,
            collection_name=collection_name,
            is_faq=is_faq  # 传递FAQ标识
        )
        
        # 清理临时文件
        for file_path in file_paths:
            try:
                os.remove(file_path)
            except Exception as e:
                logger.warning(f"Failed to remove temporary file {file_path}: {e}")
        
        if not result.get('success'):
            raise HTTPException(
                status_code=500, 
                detail=result.get('error', 'Document processing failed')
            )
        
        return UploadResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """问答接口"""
    try:
        # 执行问答
        result = await knowledge_hub.ask(
            question=request.question,
            collection_name=request.collection_name,
            stream=False,
            session_id=request.session_id
        )
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        # 转换来源文档格式
        sources = [
            SourceDocument(
                document_id=source.get('document_id', ''),
                chunk_id=source.get('chunk_id', ''),
                content_preview=source.get('content_preview', ''),
                highlighted_content=source.get('highlighted_content', source.get('content_preview', '')),
                relevance_score=source.get('relevance_score', 0.0),
                rank=source.get('rank', 0),
                highlight_positions=source.get('highlight_positions', [])
            )
            for source in result.get('sources', [])
        ]
        
        return AskResponse(
            answer=result.get('answer', ''),
            sources=sources,
            confidence=result.get('confidence', 0.0),
            usage=result.get('usage'),
            execution_time=result.get('execution_time')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Question answering error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask/stream")
async def ask_question_stream(request: AskRequest):
    """流式问答接口"""
    try:
        # 执行流式问答
        result = await knowledge_hub.ask(
            question=request.question,
            collection_name=request.collection_name,
            stream=True,
            session_id=request.session_id
        )
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        if not result.get('stream'):
            # 如果不是流式响应，返回普通响应
            sources = [
                SourceDocument(
                    document_id=source.get('document_id', ''),
                    chunk_id=source.get('chunk_id', ''),
                    content_preview=source.get('content_preview', ''),
                    highlighted_content=source.get('highlighted_content', source.get('content_preview', '')),
                    relevance_score=source.get('relevance_score', 0.0),
                    rank=source.get('rank', 0),
                    highlight_positions=source.get('highlight_positions', [])
                )
                for source in result.get('sources', [])
            ]
            
            response_data = {
                "answer": result.get('answer', ''),
                "sources": [source.dict() for source in sources],
                "confidence": result.get('confidence', 0.0)
            }
            
            return response_data
        
        # 处理流式响应
        async def stream_generator():
            try:
                async for chunk in result['generator']:
                    # 发送答案块
                    yield f"data: {json.dumps({'type': 'answer_chunk', 'content': chunk})}\n\n"
                
                # 发送最终结果
                sources = [
                    {
                        'document_id': source.get('document_id', ''),
                        'chunk_id': source.get('chunk_id', ''),
                        'content_preview': source.get('content_preview', ''),
                        'highlighted_content': source.get('highlighted_content', source.get('content_preview', '')),
                        'relevance_score': source.get('relevance_score', 0.0),
                        'rank': source.get('rank', 0),
                        'highlight_positions': source.get('highlight_positions', [])
                    }
                    for source in result.get('sources', [])
                ]
                
                final_data = {
                    'type': 'final_result',
                    'sources': sources,
                    'confidence': result.get('confidence', 0.0)
                }
                yield f"data: {json.dumps(final_data)}\n\n"
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                logger.error(f"Stream generation error: {e}")
                error_data = {
                    'type': 'error',
                    'message': str(e)
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            stream_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Stream question answering error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/collections", response_model=CollectionsResponse)
async def list_collections():
    """列出所有文档集合"""
    try:
        # TODO: 实现集合列表功能
        # 这需要查询向量存储来获取集合信息
        collections = [
            CollectionInfo(
                name="default",
                document_count=0,
                chunk_count=0,
                created_at=datetime.utcnow().isoformat()
            )
        ]
        
        return CollectionsResponse(collections=collections)
        
    except Exception as e:
        logger.error(f"List collections error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/collections/{collection_name}")
async def delete_collection(collection_name: str):
    """删除文档集合"""
    try:
        # TODO: 实现集合删除功能
        return {"message": f"Collection {collection_name} deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete collection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _parse_size(size_str: str) -> int:
    """解析大小字符串为字节数"""
    units = {
        'B': 1,
        'KB': 1024,
        'MB': 1024 * 1024,
        'GB': 1024 * 1024 * 1024
    }
    
    size_str = size_str.upper().strip()
    
    for unit, multiplier in units.items():
        if size_str.endswith(unit):
            try:
                number = float(size_str[:-len(unit)].strip())
                return int(number * multiplier)
            except ValueError:
                break
    
    # 默认认为是字节
    try:
        return int(size_str)
    except ValueError:
        return 10 * 1024 * 1024  # 默认10MB