"""节点模块测试"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio

from src.knowledge_hub_ai.nodes.question_classifier_node import QuestionClassifierNode
from src.knowledge_hub_ai.nodes.relevance_filter_node import RelevanceFilterNode
from src.knowledge_hub_ai.core.state import RAGState


class TestQuestionClassifierNode:
    """问题分类节点测试"""
    
    @pytest.fixture
    def classifier_node(self):
        """分类节点实例fixture"""
        return QuestionClassifierNode()
    
    @pytest.mark.asyncio
    async def test_simple_question_classification(self, classifier_node):
        """测试简单问题分类"""
        with patch('src.knowledge_hub_ai.providers.llm_manager.get_llm_manager') as mock_llm_mgr:
            # Mock LLM提供者返回简单分类
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.return_value = MagicMock(
                content='{"classification": "simple", "confidence": 0.95, "reasoning": "这是一个关于年假的直接询问"}',
                usage={"prompt_tokens": 50, "completion_tokens": 30}
            )
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = {
                "question": "年假是多少天？",
                "collection_name": "hr_policy"
            }
            
            result = await classifier_node(state)
            
            assert result["classification"] == "simple"
            assert result["classification_confidence"] >= 0.8
            assert "classification_details" in result
    
    @pytest.mark.asyncio
    async def test_complex_question_classification(self, classifier_node):
        """测试复杂问题分类"""
        with patch('src.knowledge_hub_ai.providers.llm_manager.get_llm_manager') as mock_llm_mgr:
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.return_value = MagicMock(
                content='{"classification": "complex", "confidence": 0.92, "reasoning": "涉及多个条件的复合问题"}',
                usage={"prompt_tokens": 60, "completion_tokens": 35}
            )
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = {
                "question": "如何分析员工流失的原因和影响？",
                "collection_name": "hr_policy"
            }
            
            result = await classifier_node(state)
            
            assert result["classification"] == "complex"
            assert result["classification_confidence"] >= 0.8
    
    @pytest.mark.asyncio
    async def test_faq_question_classification(self, classifier_node):
        """测试FAQ问题分类"""
        with patch('src.knowledge_hub_ai.providers.llm_manager.get_llm_manager') as mock_llm_mgr:
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.return_value = MagicMock(
                content='{"classification": "faq", "confidence": 0.98, "reasoning": "常见问题，有标准答案"}',
                usage={"prompt_tokens": 45, "completion_tokens": 25}
            )
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = {
                "question": "怎么申请年假？",
                "collection_name": "hr_policy"
            }
            
            result = await classifier_node(state)
            
            assert result["classification"] == "simple"
            assert result["classification_confidence"] >= 0.9
    
    @pytest.mark.asyncio
    async def test_classification_fallback(self, classifier_node):
        """测试分类失败回退机制"""
        with patch('src.knowledge_hub_ai.providers.llm_manager.get_llm_manager') as mock_llm_mgr:
            # 模拟LLM服务失败
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.side_effect = Exception("LLM服务不可用")
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = {"question": "测试问题"}
            
            result = await classifier_node(state)
            
            # 应该返回默认分类而不是抛出异常
            assert result["classification"] == "simple"
            assert result["classification_confidence"] == 0.0


class TestRelevanceFilterNode:
    """相关性过滤节点测试"""
    
    @pytest.fixture
    def filter_node(self):
        """过滤节点实例fixture"""
        return RelevanceFilterNode()
    
    def test_relevance_scoring(self, filter_node):
        """测试相关性评分"""
        documents = [
            MagicMock(content="年假5天", metadata={"score": 0.95}),
            MagicMock(content="病假规定", metadata={"score": 0.6}), 
            MagicMock(content="工作时间", metadata={"score": 0.85}),
            MagicMock(content="无关内容", metadata={"score": 0.3})
        ]
        
        state = RAGState(
            question="年假政策",
            retrieved_docs=documents,
            retrieval_scores=[0.95, 0.6, 0.85, 0.3]
        )
        
        result = filter_node._calculate_relevance_scores(state)
        
        assert len(result) == len(documents)
        # 验证评分在合理范围内
        for score in result:
            assert 0 <= score <= 1
    
    def test_threshold_filtering(self, filter_node):
        """测试阈值过滤"""
        scores = [0.95, 0.6, 0.85, 0.3, 0.75, 0.4]
        documents = [MagicMock() for _ in scores]
        
        filtered_docs, filtered_scores = filter_node._apply_threshold_filter(
            documents, scores, threshold=0.7
        )
        
        # 只应该保留分数>=0.7的文档
        assert len(filtered_docs) == 3
        assert all(score >= 0.7 for score in filtered_scores)
    
    def test_top_k_selection(self, filter_node):
        """测试Top-K选择"""
        scores = [0.95, 0.9, 0.85, 0.8, 0.75, 0.7]
        documents = [MagicMock() for _ in scores]
        
        selected_docs, selected_scores = filter_node._select_top_k(
            documents, scores, k=3
        )
        
        assert len(selected_docs) == 3
        # 验证按分数降序排列
        assert selected_scores[0] >= selected_scores[1] >= selected_scores[2]
    
    @pytest.mark.asyncio
    async def test_filter_node_integration(self, filter_node):
        """测试过滤节点集成"""
        documents = [
            MagicMock(content="相关内容1", metadata={"score": 0.95}),
            MagicMock(content="低相关性内容", metadata={"score": 0.4}),
            MagicMock(content="相关内容2", metadata={"score": 0.85}),
            MagicMock(content="无关内容", metadata={"score": 0.2})
        ]
        
        state = RAGState(
            question="测试问题",
            retrieved_docs=documents,
            retrieval_scores=[0.95, 0.4, 0.85, 0.2]
        )
        
        result = await filter_node(state)
        
        # 验证过滤结果
        assert "filtered_docs" in result
        assert "filtered_scores" in result
        assert len(result["filtered_docs"]) <= filter_node.max_documents
        assert all(score >= filter_node.relevance_threshold 
                  for score in result["filtered_scores"])


class TestNodeErrorHandling:
    """节点错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_classifier_timeout_handling(self):
        """测试分类器超时处理"""
        config = MagicMock()
        config.config = {"classification_prompts": {}}
        classifier = QuestionClassifierNode(config)
        
        with patch('src.knowledge_hub_ai.providers.llm_manager.get_llm_manager') as mock_llm_mgr:
            mock_llm_provider = AsyncMock()
            mock_llm_provider.generate.side_effect = asyncio.TimeoutError("请求超时")
            mock_llm_mgr.return_value.get_smart_provider.return_value = mock_llm_provider
            
            state = RAGState(question="测试问题")
            
            result = await classifier(state)
            
            # 超时应该返回未知分类
            assert result["classification"] == "unknown"
            assert result["confidence"] == 0.0
    
    def test_filter_empty_documents(self):
        """测试过滤空文档列表"""
        config = MagicMock()
        config.config = {"relevance_threshold": 0.7}
        filter_node = RelevanceFilterNode(config)
        
        state = RAGState(
            question="测试问题",
            retrieved_docs=[],
            retrieval_scores=[]
        )
        
        result = filter_node._filter_documents(state)
        
        assert result["filtered_docs"] == []
        assert result["filtered_scores"] == []


if __name__ == '__main__':
    pytest.main([__file__, '-v'])