"""服务模块测试"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio
from datetime import datetime

from src.knowledge_hub_ai.services.elasticsearch_service import ElasticsearchService


class TestElasticsearchService:
    """Elasticsearch服务测试"""
    
    @pytest.fixture
    def es_service(self):
        """ES服务实例fixture"""
        config = MagicMock()
        config.elasticsearch = {
            "hosts": ["http://localhost:9200"],
            "username": "test_user",
            "password": "test_password",
            "faq_index": "faq_questions"
        }
        return ElasticsearchService(config)
    
    def test_service_initialization(self, es_service):
        """测试服务初始化"""
        assert es_service is not None
        assert hasattr(es_service, 'faq_index')
        assert es_service.faq_index == "faq_questions"
    
    @pytest.mark.asyncio
    async def test_faq_storage(self, es_service):
        """测试FAQ存储"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.index.return_value = {"result": "created", "_id": "test_id"}
            mock_es_client.return_value = mock_client
            
            faq_data = {
                "question": "怎么申请年假？",
                "answer": "员工可通过OA系统提交年假申请...",
                "category": "hr_policy",
                "keywords": ["年假", "申请", "流程"],
                "created_at": datetime.now()
            }
            
            result = await es_service.store_faq(faq_data)
            
            assert result["success"] is True
            assert "document_id" in result
            mock_client.index.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_faq_retrieval(self, es_service):
        """测试FAQ检索"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.search.return_value = {
                "hits": {
                    "hits": [
                        {
                            "_source": {
                                "question": "怎么申请年假？",
                                "answer": "通过OA系统申请",
                                "category": "hr_policy",
                                "confidence": 0.95
                            },
                            "_score": 0.95
                        }
                    ]
                }
            }
            mock_es_client.return_value = mock_client
            
            result = await es_service.search_faq("年假申请流程", top_k=3)
            
            assert len(result["results"]) > 0
            assert "question" in result["results"][0]
            assert "answer" in result["results"][0]
            assert result["results"][0]["confidence"] > 0
    
    @pytest.mark.asyncio
    async def test_bulk_faq_storage(self, es_service):
        """测试批量FAQ存储"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.bulk.return_value = {
                "errors": False,
                "items": [
                    {"index": {"result": "created", "_id": "id1"}},
                    {"index": {"result": "created", "_id": "id2"}}
                ]
            }
            mock_es_client.return_value = mock_client
            
            faq_list = [
                {
                    "question": "问题1",
                    "answer": "答案1", 
                    "category": "category1"
                },
                {
                    "question": "问题2", 
                    "answer": "答案2",
                    "category": "category2"
                }
            ]
            
            result = await es_service.bulk_store_faqs(faq_list)
            
            assert result["success"] is True
            assert result["processed_count"] == 2
            assert len(result["document_ids"]) == 2
    
    @pytest.mark.asyncio
    async def test_faq_update(self, es_service):
        """测试FAQ更新"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.update.return_value = {"result": "updated"}
            mock_es_client.return_value = mock_client
            
            update_data = {
                "answer": "更新后的答案",
                "category": "updated_category"
            }
            
            result = await es_service.update_faq("test_doc_id", update_data)
            
            assert result["success"] is True
            mock_client.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_faq_deletion(self, es_service):
        """测试FAQ删除"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.delete.return_value = {"result": "deleted"}
            mock_es_client.return_value = mock_client
            
            result = await es_service.delete_faq("test_doc_id")
            
            assert result["success"] is True
            mock_client.delete.assert_called_once_with(
                index=es_service.faq_index,
                id="test_doc_id"
            )


class TestFAQClassificationLogic:
    """FAQ分类逻辑测试"""
    
    def test_question_similarity_scoring(self, es_service):
        """测试问题相似度评分"""
        query = "怎么请假？"
        faq_questions = [
            "怎么申请年假？",
            "病假怎么休？", 
            "事假申请流程",
            "婚假产假规定"
        ]
        
        similarities = es_service._calculate_similarities(query, faq_questions)
        
        assert len(similarities) == len(faq_questions)
        # 相似度应该在0-1之间
        for sim in similarities:
            assert 0 <= sim <= 1
    
    def test_keyword_matching(self, es_service):
        """测试关键词匹配"""
        query = "年假申请需要什么材料？"
        faq_keywords = [
            ["年假", "申请", "流程"],
            ["病假", "证明", "医院"],
            ["事假", "理由", "审批"]
        ]
        
        matches = es_service._match_keywords(query, faq_keywords)
        
        assert isinstance(matches, list)
        # 第一个FAQ应该有较高的匹配度
        assert len(matches) > 0
        assert matches[0] >= 0
    
    def test_confidence_calculation(self, es_service):
        """测试置信度计算"""
        similarity_score = 0.85
        keyword_match_score = 0.9
        
        confidence = es_service._calculate_confidence(
            similarity_score, keyword_match_score
        )
        
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 1
        # 置信度应该综合两个分数
        assert confidence >= max(similarity_score, keyword_match_score) * 0.8


class TestServiceErrorHandling:
    """服务错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_connection_failure(self):
        """测试连接失败处理"""
        config = MagicMock()
        config.elasticsearch = {"hosts": ["http://invalid:9200"]}
        es_service = ElasticsearchService(config)
        
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_es_client.side_effect = Exception("连接失败")
            
            result = await es_service.search_faq("测试问题")
            
            # 连接失败应该返回空结果而不是异常
            assert result["success"] is False
            assert result["results"] == []
    
    @pytest.mark.asyncio
    async def test_index_not_found(self, es_service):
        """测试索引不存在处理"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.search.side_effect = Exception("索引不存在")
            mock_es_client.return_value = mock_client
            
            result = await es_service.search_faq("测试问题")
            
            assert result["success"] is False
            assert "error" in result
    
    @pytest.mark.asyncio
    async def test_bulk_operation_errors(self, es_service):
        """测试批量操作错误处理"""
        with patch('elasticsearch.AsyncElasticsearch') as mock_es_client:
            mock_client = AsyncMock()
            mock_client.bulk.return_value = {
                "errors": True,
                "items": [
                    {"index": {"error": "文档格式错误"}},
                    {"index": {"result": "created"}}
                ]
            }
            mock_es_client.return_value = mock_client
            
            faq_list = [{"question": "测试", "answer": "答案"}]
            
            result = await es_service.bulk_store_faqs(faq_list)
            
            # 应该返回部分成功的状态
            assert result["success"] is False  # 因为有错误
            assert result["processed_count"] == 1  # 但仍处理了1个


class TestServiceConfiguration:
    """服务配置测试"""
    
    def test_default_configuration(self):
        """测试默认配置"""
        config = MagicMock()
        config.elasticsearch = {
            "hosts": ["http://localhost:9200"]
            # 其他配置使用默认值
        }
        
        es_service = ElasticsearchService(config)
        
        # 验证默认值
        assert es_service.faq_index == "faq_questions"
        assert es_service.similarity_threshold == 0.7
    
    def test_custom_configuration(self):
        """测试自定义配置"""
        config = MagicMock()
        config.elasticsearch = {
            "hosts": ["http://custom:9200"],
            "faq_index": "custom_faq_index",
            "similarity_threshold": 0.8
        }
        
        es_service = ElasticsearchService(config)
        
        assert es_service.faq_index == "custom_faq_index"
        assert es_service.similarity_threshold == 0.8


if __name__ == '__main__':
    pytest.main([__file__, '-v'])