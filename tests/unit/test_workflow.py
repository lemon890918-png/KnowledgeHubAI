"""工作流模块测试"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio

from src.knowledge_hub_ai.core.workflow import RAGWorkflow
from src.knowledge_hub_ai.core.state import RAGState


class TestRAGWorkflow:
    """RAG工作流测试"""
    
    @pytest.fixture
    def workflow(self):
        """工作流实例fixture"""
        return RAGWorkflow()
    
    def test_workflow_initialization(self, workflow):
        """测试工作流初始化"""
        assert workflow is not None
        assert hasattr(workflow, 'workflow')
        assert hasattr(workflow, 'checkpointer')
    
    @pytest.mark.asyncio
    async def test_classification_flow(self, workflow):
        """测试问题分类流程"""
        # Mock分类节点
        with patch('src.knowledge_hub_ai.nodes.question_classifier_node.QuestionClassifierNode') as mock_node:
            mock_instance = AsyncMock()
            mock_instance.return_value = {
                "classification": "simple",
                "confidence": 0.95
            }
            mock_node.return_value = mock_instance
            
            state = RAGState(
                question="年假是多少天？",
                collection_name="hr_policy"
            )
            
            # 执行分类步骤
            result = await workflow._classify_question_node(state)
            
            assert result.classification in ["simple", "complex", "faq"]
            assert isinstance(result.classification_confidence, float)
    
    @pytest.mark.asyncio
    async def test_retrieval_flow(self, workflow):
        """测试文档检索流程"""
        with patch('src.knowledge_hub_ai.core.workflow.get_vector_store_manager') as mock_vs_mgr:
            # Mock向量存储
            mock_vs_provider = AsyncMock()
            mock_vs_provider.search.return_value = MagicMock(
                documents=[
                    MagicMock(content="年假5天", metadata={"source": "policy.pdf"}),
                    MagicMock(content="工作满一年", metadata={"source": "policy.pdf"})
                ],
                scores=[0.95, 0.85],
                distances=[0.05, 0.15]
            )
            mock_vs_mgr.return_value.get_provider.return_value = mock_vs_provider
            
            state = RAGState(
                question="年假是多少天？",
                collection_name="hr_policy",
                classification="simple"
            )
            
            # 执行检索步骤
            result = await workflow._retrieve_documents_node(state)
            
            assert len(result.retrieved_documents) > 0
            assert hasattr(result, 'retrieval_scores')
    
    @pytest.mark.asyncio
    async def test_answer_generation_flow(self, workflow):
        """测试答案生成流程"""
        with patch('src.knowledge_hub_ai.core.workflow.get_llm_manager') as mock_llm_mgr:
            # Mock LLM提供者
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.return_value = MagicMock(
                content="根据公司政策，员工年假为5天。",
                usage={"prompt_tokens": 100, "completion_tokens": 50}
            )
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = RAGState(
                question="年假是多少天？",
                collection_name="hr_policy",
                classification="simple",
                retrieved_documents=[{"content": "年假5天"}, {"content": "工作满一年"}]
            )
            
            # 执行生成步骤
            result = await workflow._generate_answer_node(state)
            
            assert result.answer != ""
            assert result.answer_confidence > 0
            assert len(result.answer_sources) >= 0
    
    @pytest.mark.asyncio
    async def test_full_qa_pipeline(self, workflow):
        """测试完整问答管道"""
        # Mock整个管道
        with patch.multiple('src.knowledge_hub_ai.core.workflow',
                           get_llm_manager=MagicMock(),
                           get_embedding_manager=MagicMock(),
                           get_vector_store_manager=MagicMock()):
            
            # 设置Mock返回值
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.return_value = MagicMock(
                content="测试回答",
                usage={"prompt_tokens": 50, "completion_tokens": 30}
            )
            
            mock_emb_provider = AsyncMock()
            mock_emb_provider.embed_text.return_value = [0.1] * 384
            
            mock_vs_provider = AsyncMock()
            mock_vs_provider.search.return_value = MagicMock(
                documents=[MagicMock(content="测试文档", metadata={})],
                scores=[0.9],
                distances=[0.1]
            )
            
            # 执行完整流程
            question = "测试问题"
            collection = "test_collection"
            
            result = await workflow.run(question, collection)
            
            assert "answer" in result
            assert "sources" in result
            assert "confidence" in result
            assert isinstance(result["confidence"], float)


class TestWorkflowErrorHandling:
    """工作流错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_classification_failure(self):
        """测试分类失败处理"""
        workflow = RAGWorkflow()
        
        with patch('src.knowledge_hub_ai.nodes.question_classifier_node.QuestionClassifierNode') as mock_node:
            mock_node.side_effect = Exception("分类服务不可用")
            
            state = RAGState(question="测试问题")
            
            # 应该优雅降级而不是崩溃
            result = await workflow._classify_question(state)
            assert result.classification == "unknown"  # 默认分类
    
    @pytest.mark.asyncio
    async def test_retrieval_timeout(self):
        """测试检索超时处理"""
        workflow = RAGWorkflow()
        
        with patch('src.knowledge_hub_ai.core.workflow.get_vector_store_manager') as mock_vs_mgr:
            mock_vs_provider = AsyncMock()
            mock_vs_provider.search.side_effect = asyncio.TimeoutError("检索超时")
            mock_vs_mgr.return_value.get_provider.return_value = mock_vs_provider
            
            state = RAGState(
                question="测试问题",
                classification="simple"
            )
            
            result = await workflow._retrieve_documents(state)
            assert result.retrieved_docs == []  # 空结果而不是异常
    
    @pytest.mark.asyncio
    async def test_llm_failure_recovery(self):
        """测试LLM失败恢复"""
        workflow = RAGWorkflow()
        
        with patch('src.knowledge_hub_ai.core.workflow.get_llm_manager') as mock_llm_mgr:
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.side_effect = Exception("LLM服务错误")
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = RAGState(
                question="测试问题",
                retrieved_docs=["文档1", "文档2"]
            )
            
            result = await workflow._generate_answer(state)
            # 应该返回默认回答而不是抛出异常
            assert "抱歉" in result.answer or result.answer != ""


if __name__ == '__main__':
    pytest.main([__file__, '-v'])