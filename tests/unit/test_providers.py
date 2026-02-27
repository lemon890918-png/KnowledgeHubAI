"""提供者模块测试"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.knowledge_hub_ai.providers.base import (
    BaseLLMProvider, LLMResponse, 
    BaseEmbeddingProvider, EmbeddingResult,
    BaseRerankProvider, RerankResult,
    BaseVectorStore, VectorDocument, SearchResult,
    ProviderFactory, ProviderConfig, ProviderType
)


class TestLLMProvider:
    """LLM提供者测试"""
    
    @pytest.mark.asyncio
    async def test_llm_response_structure(self):
        """测试LLM响应结构"""
        response = LLMResponse(
            content="测试回答",
            model="test-model",
            usage={"prompt_tokens": 10, "completion_tokens": 20},
            finish_reason="stop"
        )
        
        assert response.content == "测试回答"
        assert response.model == "test-model"
        assert response.usage["prompt_tokens"] == 10
        assert response.finish_reason == "stop"
    
    def test_base_llm_provider_abstract(self):
        """测试抽象基类不能实例化"""
        with pytest.raises(TypeError):
            BaseLLMProvider(ProviderConfig("test", ProviderType.LLM, {}))


class TestEmbeddingProvider:
    """Embedding提供者测试"""
    
    def test_embedding_result_structure(self):
        """测试Embedding结果结构"""
        result = EmbeddingResult(
            embeddings=[[0.1, 0.2], [0.3, 0.4]],
            texts=["文本1", "文本2"],
            model="test-embedding-model",
            dimensions=2,
            usage={"total_characters": 100}
        )
        
        assert len(result.embeddings) == 2
        assert result.dimensions == 2
        assert result.model == "test-embedding-model"
    
    def test_base_embedding_provider_abstract(self):
        """测试抽象基类不能实例化"""
        with pytest.raises(TypeError):
            BaseEmbeddingProvider(ProviderConfig("test", ProviderType.EMBEDDING, {}))


class TestRerankProvider:
    """重排序提供者测试"""
    
    def test_rerank_result_structure(self):
        """测试重排序结果结构"""
        result = RerankResult(
            query="测试查询",
            documents=["文档1", "文档2"],
            scores=[0.9, 0.8],
            indices=[0, 1],
            model="test-rerank-model"
        )
        
        assert result.query == "测试查询"
        assert len(result.documents) == 2
        assert result.scores[0] == 0.9


class TestVectorStore:
    """向量存储测试"""
    
    def test_vector_document_structure(self):
        """测试向量文档结构"""
        doc = VectorDocument(
            id="test-doc-1",
            content="测试文档内容",
            embedding=[0.1, 0.2, 0.3],
            metadata={"source": "test"},
            collection="test-collection"
        )
        
        assert doc.id == "test-doc-1"
        assert doc.content == "测试文档内容"
        assert len(doc.embedding) == 3
    
    def test_search_result_structure(self):
        """测试搜索结果结构"""
        doc = VectorDocument("test", "content", [0.1], {}, "test")
        result = SearchResult(
            documents=[doc],
            scores=[0.95],
            distances=[0.05]
        )
        
        assert len(result.documents) == 1
        assert result.scores[0] == 0.95


class TestProviderFactory:
    """提供者工厂测试"""
    
    def test_register_and_create_provider(self):
        """测试注册和创建提供者"""
        
        class MockProvider:
            def __init__(self, config):
                self.config = config
        
        # 注册提供者
        ProviderFactory.register("mock", MockProvider)
        
        # 创建提供者
        config = ProviderConfig("mock", ProviderType.LLM, {"test": "value"})
        provider = ProviderFactory.create("mock", config)
        
        assert isinstance(provider, MockProvider)
        assert provider.config.provider_name == "mock"
    
    def test_get_available_providers(self):
        """测试获取可用提供者"""
        providers = ProviderFactory.get_available_providers()
        assert isinstance(providers, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])