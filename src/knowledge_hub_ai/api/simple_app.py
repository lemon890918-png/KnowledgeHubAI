"""简化版FastAPI应用用于测试"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import os
import uuid
import json

app = FastAPI(title="KnowledgeHubAI Test API")

# 模拟数据存储
uploaded_documents = []

# 请求/响应模型
class AskRequest(BaseModel):
    question: str
    collection_name: str = "default"
    session_id: Optional[str] = None

# 模拟问答响应
class AskResponse(BaseModel):
    answer: str
    sources: List[dict] = []
    confidence: float = 0.0

@app.get("/")
async def root():
    return {"message": "Hello World", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "KnowledgeHubAI", "uptime": "running"}

@app.post("/upload")
async def upload_documents(
    files: List[UploadFile] = File(...),
    collection_name: str = Form("default"),
    is_faq: bool = Form(False)
):
    """文档上传接口"""
    try:
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        # 模拟文件处理
        saved_files = []
        for file in files:
            # 生成唯一文件名
            file_id = str(uuid.uuid4())
            filename = f"{file_id}_{file.filename}"
            
            # 模拟保存文件信息
            file_info = {
                "id": file_id,
                "original_name": file.filename,
                "saved_name": filename,
                "size": file.size,
                "content_type": file.content_type,
                "collection": collection_name,
                "is_faq": is_faq,
                "status": "processed"
            }
            
            uploaded_documents.append(file_info)
            saved_files.append(file_info)
            
            print(f"Processed file: {file.filename} -> {filename}")
        
        return {
            "success": True,
            "message": f"Successfully uploaded {len(files)} files",
            "files": saved_files,
            "collection_name": collection_name,
            "is_faq": is_faq,
            "total_documents": len(uploaded_documents)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """问答接口"""
    try:
        question = request.question.lower()
        
        # 模拟智能回答
        if "年假" in question or "假期" in question:
            answer = "根据公司制度，员工享有带薪年假。工作满1年可享受5天年假，满10年10天，满20年15天。"
            confidence = 0.95
        elif "加班" in question:
            answer = "公司实行标准工时制度。工作日加班按1.5倍工资计算，周末加班按2倍工资计算。"
            confidence = 0.92
        elif "报销" in question:
            answer = "差旅费、办公用品、通讯费等可按规定标准报销。需在费用发生后30天内提交报销申请。"
            confidence = 0.88
        elif "考勤" in question or "打卡" in question:
            answer = "工作时间：周一至周五，上午9:00-12:00，下午13:30-18:00。需按时打卡。"
            confidence = 0.90
        elif "福利" in question:
            answer = "公司提供五险一金、带薪病假、节日福利和培训机会等员工福利。"
            confidence = 0.85
        else:
            answer = "您好！我是企业知识库助手。基于您提供的文档内容，我无法找到相关答案。请提供更多具体信息或上传相关文档。"
            confidence = 0.30
        
        # 模拟来源文档
        sources = [
            {
                "document_id": "doc_001",
                "content_preview": "公司规章制度相关内容...",
                "relevance_score": confidence,
                "rank": 1
            }
        ] if confidence > 0.5 else []
        
        return AskResponse(
            answer=answer,
            sources=sources,
            confidence=confidence
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents")
async def list_documents():
    """列出已上传的文档"""
    return {
        "total": len(uploaded_documents),
        "documents": uploaded_documents
    }

@app.get("/providers")
async def list_providers():
    """列出可用的向量存储提供者"""
    # 模拟可用的提供者列表
    providers = [
        {
            "name": "chroma",
            "type": "vector_store",
            "status": "available",
            "description": "ChromaDB向量数据库"
        },
        {
            "name": "pgvector",
            "type": "vector_store", 
            "status": "available",
            "description": "PostgreSQL + pgvector向量数据库"
        },
        {
            "name": "mock",
            "type": "llm",
            "status": "available",
            "description": "Mock LLM提供者"
        }
    ]
    
    return {
        "total": len(providers),
        "providers": providers
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)