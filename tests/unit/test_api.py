"""API模块测试"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
import json

from src.knowledge_hub_ai.api.app import create_app
from src.knowledge_hub_ai.api.models import (
    UploadRequest, AskRequest, 
    HealthCheckResponse, SourceDocument
)


class TestAPIEndpoints:
    """API端点测试"""
    
    @pytest.fixture
    def client(self):
        """测试客户端fixture"""
        app = create_app()
        return TestClient(app)
    
    @patch('src.knowledge_hub_ai.api.handlers.get_knowledge_hub_ai')
    def test_health_check(self, mock_get_knowledge_hub, client):
        """测试健康检查接口"""
        mock_knowledge_hub = AsyncMock()
        mock_get_knowledge_hub.return_value = mock_knowledge_hub
        
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "timestamp" in data
    
    @patch('src.knowledge_hub_ai.api.handlers.get_knowledge_hub_ai')
    def test_ask_question(self, mock_get_knowledge_hub, client):
        """测试问答接口"""
        # Mock知识库响应
        mock_knowledge_hub = AsyncMock()
        mock_knowledge_hub.ask.return_value = {
            "answer": "测试回答",
            "sources": [
                {
                    "document_id": "doc1",
                    "content_preview": "文档预览",
                    "relevance_score": 0.9,
                    "rank": 1
                }
            ],
            "confidence": 0.95,
            "usage": {"prompt_tokens": 10, "completion_tokens": 20}
        }
        mock_get_knowledge_hub.return_value = mock_knowledge_hub
        
        # 发送请求
        request_data = {
            "question": "测试问题",
            "collection_name": "test_collection"
        }
        
        response = client.post("/api/v1/ask", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["answer"] == "测试回答"
        assert len(data["sources"]) == 1
        assert data["confidence"] == 0.95
    
    def test_ask_question_validation(self, client):
        """测试问答接口参数验证"""
        # 测试空问题
        response = client.post("/api/v1/ask", json={"question": ""})
        assert response.status_code == 422
        
        # 测试问题过长
        long_question = "a" * 2001
        response = client.post("/api/v1/ask", json={"question": long_question})
        assert response.status_code == 422
    
    @patch('src.knowledge_hub_ai.api.handlers.get_knowledge_hub_ai')
    def test_streaming_ask(self, mock_get_knowledge_hub, client):
        """测试流式问答接口"""
        mock_knowledge_hub = AsyncMock()
        mock_knowledge_hub.ask.return_value = {
            "stream": True,
            "generator": self._mock_stream_generator(),
            "sources": [],
            "confidence": 0.9
        }
        mock_get_knowledge_hub.return_value = mock_knowledge_hub
        
        request_data = {
            "question": "测试问题",
            "stream": True
        }
        
        response = client.post("/api/v1/ask/stream", json=request_data)
        
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
    
    @patch('src.knowledge_hub_ai.api.handlers.get_knowledge_hub_ai')
    def test_upload_documents(self, mock_get_knowledge_hub, client):
        """测试文档上传接口"""
        mock_knowledge_hub = AsyncMock()
        mock_knowledge_hub.upload_documents.return_value = {
            "success": True,
            "processed_documents": 2,
            "document_chunks": 15,
            "collection_name": "test_collection"
        }
        mock_get_knowledge_hub.return_value = mock_knowledge_hub
        
        # 模拟文件上传
        files = [
            ("files", ("test1.txt", b"test content 1", "text/plain")),
            ("files", ("test2.txt", b"test content 2", "text/plain"))
        ]
        data = {"collection_name": "test_collection"}
        
        response = client.post("/api/v1/upload", files=files, data=data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["processed_documents"] == 2
    
    def test_list_collections(self, client):
        """测试列出集合接口"""
        response = client.get("/api/v1/collections")
        
        assert response.status_code == 200
        data = response.json()
        assert "collections" in data


class TestAPIDataModels:
    """API数据模型测试"""
    
    def test_upload_request_model(self):
        """测试上传请求模型"""
        request = UploadRequest(collection_name="test_collection")
        assert request.collection_name == "test_collection"
        
        # 测试默认值
        default_request = UploadRequest()
        assert default_request.collection_name == "default"
    
    def test_ask_request_model(self):
        """测试问答请求模型"""
        request = AskRequest(
            question="测试问题",
            collection_name="test_collection",
            stream=True
        )
        
        assert request.question == "测试问题"
        assert request.collection_name == "test_collection"
        assert request.stream is True
    
    def test_source_document_model(self):
        """测试来源文档模型"""
        doc = SourceDocument(
            document_id="doc1",
            content_preview="文档预览",
            relevance_score=0.95,
            rank=1
        )
        
        assert doc.document_id == "doc1"
        assert doc.relevance_score == 0.95
        assert doc.rank == 1


# 辅助方法
async def _mock_stream_generator():
    """模拟流式生成器"""
    yield "测试"
    yield "回答"
    yield "内容"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])