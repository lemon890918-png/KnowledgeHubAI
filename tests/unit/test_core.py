"""核心模块测试"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio

from src.knowledge_hub_ai.core.state import RAGState, WorkflowState
from src.knowledge_hub_ai.core.prompt_manager import PromptManager, PromptTemplate
from src.knowledge_hub_ai.core.skill_manager import SkillManager, AgentSkill, SkillType


class TestRAGState:
    """RAG状态测试"""
    
    def test_rag_state_initialization(self):
        """测试RAG状态初始化"""
        state = RAGState(
            question="测试问题",
            collection_name="test_collection"
        )
        
        assert state.question == "测试问题"
        assert state.collection_name == "test_collection"
        assert state.classification == ""
        assert state.answer == ""
    
    def test_rag_state_to_dict(self):
        """测试状态转换为字典"""
        state = RAGState(question="测试")
        state_dict = state.to_dict()
        
        assert isinstance(state_dict, dict)
        assert state_dict["question"] == "测试"
    
    def test_rag_state_from_dict(self):
        """测试从字典创建状态"""
        data = {
            "question": "测试问题",
            "collection_name": "test",
            "classification": "simple"
        }
        
        state = RAGState.from_dict(data)
        assert state.question == "测试问题"
        assert state.collection_name == "test"
        assert state.classification == "simple"


class TestPromptManager:
    """Prompt管理器测试"""
    
    def test_prompt_template_creation(self):
        """测试Prompt模板创建"""
        template = PromptTemplate(
            name="test_template",
            template="问题：{question}\n回答：",
            variables=["question"],
            description="测试模板"
        )
        
        assert template.name == "test_template"
        assert template.variables == ["question"]
        assert "question" in template.template
    
    def test_prompt_template_formatting(self):
        """测试模板格式化"""
        template = PromptTemplate(
            name="qa_template",
            template="问题：{question}\n上下文：{context}",
            variables=["question", "context"]
        )
        
        formatted = template.format(question="你好", context="这是上下文")
        assert "问题：你好" in formatted
        assert "上下文：这是上下文" in formatted
    
    def test_prompt_manager_default_templates(self):
        """测试默认模板加载"""
        manager = PromptManager()
        
        # 检查默认模板是否存在
        assert manager.get_template("qa_basic") is not None
        assert manager.get_template("classification_simple") is not None
    
    def test_prompt_manager_custom_template(self):
        """测试自定义模板"""
        manager = PromptManager()
        
        template = PromptTemplate(
            name="custom_template",
            template="自定义：{content}",
            variables=["content"]
        )
        
        manager.add_template(template)
        retrieved = manager.get_template("custom_template")
        
        assert retrieved is not None
        assert retrieved.name == "custom_template"


class TestSkillManager:
    """技能管理器测试"""
    
    @pytest.mark.asyncio
    async def test_agent_skill_creation(self):
        """测试Agent技能创建"""
        async def mock_function(param1: str, param2: int):
            return {"result": f"{param1}-{param2}"}
        
        skill = AgentSkill(
            name="test_skill",
            skill_type=SkillType.CUSTOM,
            function=mock_function,
            description="测试技能",
            parameters={"param1": "str", "param2": "int"}
        )
        
        assert skill.name == "test_skill"
        assert skill.skill_type == SkillType.CUSTOM
        assert callable(skill.function)
    
    @pytest.mark.asyncio
    async def test_skill_execution(self):
        """测试技能执行"""
        manager = SkillManager()
        
        # 测试内置技能
        result = await manager.execute_skill(
            "document_retrieval",
            query="测试查询",
            collection="test_collection",
            top_k=5
        )
        
        # 结果应该是字典格式
        assert isinstance(result, dict)
    
    def test_skill_listing(self):
        """测试技能列表"""
        manager = SkillManager()
        
        skills = manager.list_skills()
        assert isinstance(skills, list)
        assert len(skills) > 0
        
        # 测试按类型筛选
        retrieval_skills = manager.list_skills(SkillType.RETRIEVAL)
        assert isinstance(retrieval_skills, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])