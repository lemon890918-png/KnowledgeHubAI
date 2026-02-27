"""集成测试"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
import tempfile
import os

from src.knowledge_hub_ai.core import KnowledgeHubAI
from src.knowledge_hub_ai.providers.mock_llm_provider import MockLLMProvider
from src.knowledge_hub_ai.providers.sentence_transformer_provider import SentenceTransformerProvider


class TestKnowledgeHubIntegration:
    """知识库集成测试"""
    
    @pytest.fixture
    async def knowledge_hub(self):
        """知识库实例fixture"""
        hub = KnowledgeHubAI()
        await hub.initialize()
        yield hub
        await hub.cleanup()
    
    @pytest.mark.asyncio
    async def test_complete_qa_flow(self, knowledge_hub):
        """测试完整的问答流程"""
        with patch('src.knowledge_hub_ai.core.workflow.get_llm_manager') as mock_llm_mgr:
            with patch('src.knowledge_hub_ai.core.workflow.get_embedding_manager') as mock_emb_mgr:
                # Mock LLM管理器
                mock_llm_provider = AsyncMock()
                mock_llm_provider.generate.return_value = MagicMock(
                    content="根据文档内容，年假为5天",
                    usage={"prompt_tokens": 50, "completion_tokens": 20}
                )
                mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
                
                # Mock Embedding管理器
                mock_emb_provider = AsyncMock()
                mock_emb_provider.embed_text.return_value = [0.1] * 384
                mock_emb_mgr.return_value.get_provider.return_value = mock_emb_provider
                
                # Mock向量存储
                with patch('src.knowledge_hub_ai.core.workflow.get_vector_store_manager') as mock_vs_mgr:
                    mock_vs_provider = AsyncMock()
                    mock_vs_provider.search.return_value = MagicMock(
                        documents=[],
                        scores=[],
                        distances=[]
                    )
                    mock_vs_mgr.return_value.get_provider.return_value = mock_vs_provider
                    
                    # 执行问答
                    result = await knowledge_hub.ask(
                        question="年假是多少天？",
                        collection_name="test_collection"
                    )
                    
                    # 验证结果
                    assert "answer" in result
                    assert "sources" in result
                    assert "confidence" in result
                    assert isinstance(result["confidence"], float)
    
    @pytest.mark.asyncio
    async def test_document_upload_flow(self, knowledge_hub):
        """测试文档上传流程"""
        # 创建测试文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("员工年假制度：工作满1年不满10年的，年休假5天")
            test_file_path = f.name
        
        try:
            with patch('src.knowledge_hub_ai.core.workflow.DocumentParserFactory') as mock_factory:
                # Mock文档解析器
                mock_parser = AsyncMock()
                mock_parser.parse.return_value = MagicMock(
                    document_id="test_doc_1",
                    filename="test.txt",
                    content="测试内容",
                    chunks=[MagicMock(chunk_id="chunk_1", content="测试块")],
                    metadata={},
                    file_type="txt"
                )
                mock_factory.get_parser.return_value = mock_parser
                
                # Mock向量存储
                with patch('src.knowledge_hub_ai.core.workflow.get_vector_store_manager') as mock_vs_mgr:
                    mock_vs_provider = AsyncMock()
                    mock_vs_provider.add_documents.return_value = ["doc_1"]
                    mock_vs_mgr.return_value.get_provider.return_value = mock_vs_provider
                    
                    # 执行上传
                    result = await knowledge_hub.upload_documents(
                        file_paths=[test_file_path],
                        collection_name="test_collection"
                    )
                    
                    # 验证结果
                    assert result["success"] is True
                    assert result["processed_documents"] == 1
                    
        finally:
            # 清理测试文件
            os.unlink(test_file_path)
    
    @pytest.mark.asyncio
    async def test_error_handling(self, knowledge_hub):
        """测试错误处理"""
        # 测试LLM错误
        with patch('src.knowledge_hub_ai.core.workflow.get_llm_manager') as mock_llm_mgr:
            mock_llm_mgr.return_value.get_smart_provider.side_effect = Exception("LLM服务不可用")
            
            result = await knowledge_hub.ask("测试问题", "test_collection")
            
            assert "error" in result
            assert "answer" in result  # 应该有默认回答
    
    @pytest.mark.asyncio
    async def test_streaming_response(self, knowledge_hub):
        """测试流式响应"""
        with patch('src.knowledge_hub_ai.core.workflow.get_llm_manager') as mock_llm_mgr:
            # Mock流式LLM提供者
            mock_llm_provider = AsyncMock()
            
            async def mock_stream_generate(*args, **kwargs):
                yield "测试"
                yield "流式"
                yield "回答"
            
            mock_llm_provider.stream_generate = mock_stream_generate
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            # 执行流式问答
            result = await knowledge_hub.ask(
                question="测试问题",
                collection_name="test_collection",
                stream=True
            )
            
            assert result["stream"] is True
            assert "generator" in result


class TestComponentIntegration:
    """组件集成测试"""
    
    @pytest.mark.asyncio
    async def test_provider_chain(self):
        """测试提供者链"""
        # 测试LLM提供者
        llm_config = MagicMock()
        llm_config.config = {"responses": {"fallback": "测试回答"}}
        llm_provider = MockLLMProvider(llm_config)
        await llm_provider.initialize()
        
        response = await llm_provider.generate("测试问题")
        assert "测试回答" in response.content
        
        # 测试Embedding提供者
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.encode.return_value = [[0.1] * 384]
            mock_st.return_value = mock_model
            
            emb_config = MagicMock()
            emb_config.config = {
                "model_name": "test-model",
                "dimension": 384
            }
            emb_provider = SentenceTransformerProvider(emb_config)
            
            await emb_provider.initialize()
            embedding = await emb_provider.embed_text("测试文本")
            
            assert len(embedding) == 384
            assert isinstance(embedding[0], float)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])