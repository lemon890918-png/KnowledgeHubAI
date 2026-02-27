"""Agent技能管理器"""

from typing import Dict, Any, List, Callable, Optional
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SkillType(Enum):
    """技能类型枚举"""
    RETRIEVAL = "retrieval"
    ANALYSIS = "analysis"
    FORMATTING = "formatting"
    VALIDATION = "validation"
    CUSTOM = "custom"


@dataclass
class AgentSkill:
    """Agent技能数据类"""
    name: str
    skill_type: SkillType
    function: Callable
    description: str
    parameters: Dict[str, Any] = None
    enabled: bool = True


class SkillManager:
    """Agent技能管理器"""
    
    def __init__(self):
        self.skills: Dict[str, AgentSkill] = {}
        self._register_builtin_skills()
    
    def _register_builtin_skills(self):
        """注册内置技能"""
        builtin_skills = [
            AgentSkill(
                name="document_retrieval",
                skill_type=SkillType.RETRIEVAL,
                function=self._document_retrieval_skill,
                description="从知识库检索相关文档",
                parameters={
                    "query": "str",
                    "collection": "str",
                    "top_k": "int"
                }
            ),
            
            AgentSkill(
                name="content_analysis",
                skill_type=SkillType.ANALYSIS,
                function=self._content_analysis_skill,
                description="分析文档内容的相关性和质量",
                parameters={
                    "content": "str",
                    "query": "str"
                }
            ),
            
            AgentSkill(
                name="answer_formatting",
                skill_type=SkillType.FORMATTING,
                function=self._answer_formatting_skill,
                description="格式化答案输出",
                parameters={
                    "answer": "str",
                    "sources": "list",
                    "format_type": "str"
                }
            ),
            
            AgentSkill(
                name="confidence_scoring",
                skill_type=SkillType.VALIDATION,
                function=self._confidence_scoring_skill,
                description="计算答案置信度",
                parameters={
                    "answer": "str",
                    "sources": "list",
                    "query": "str"
                }
            )
        ]
        
        for skill in builtin_skills:
            self.skills[skill.name] = skill
            logger.debug(f"Registered builtin skill: {skill.name}")
    
    async def _document_retrieval_skill(self, query: str, collection: str, top_k: int = 5) -> Dict[str, Any]:
        """文档检索技能"""
        try:
            from ..providers.vector_store_manager import get_vector_store_manager
            from ..providers.embedding_manager import get_embedding_manager
            
            # 向量化查询
            embedding_manager = get_embedding_manager()
            embedding_provider = await embedding_manager.get_provider()
            query_embedding = await embedding_provider.embed_text(query)
            
            # 检索文档
            vector_store_manager = get_vector_store_manager()
            vector_store = await vector_store_manager.get_provider()
            search_result = await vector_store.search(
                query_embedding=query_embedding,
                collection_name=collection,
                top_k=top_k
            )
            
            return {
                "documents": [
                    {
                        "id": doc.id,
                        "content": doc.content,
                        "metadata": doc.metadata,
                        "score": score
                    }
                    for doc, score in zip(search_result.documents, search_result.scores)
                ],
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Document retrieval skill failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _content_analysis_skill(self, content: str, query: str) -> Dict[str, Any]:
        """内容分析技能"""
        try:
            # 简单的相关性分析
            query_words = set(query.lower().split())
            content_words = set(content.lower().split())
            
            if not content_words:
                return {"relevance_score": 0.0, "word_overlap": 0, "success": True}
            
            overlap = len(query_words.intersection(content_words))
            total_words = len(query_words.union(content_words))
            
            relevance_score = overlap / total_words if total_words > 0 else 0.0
            
            return {
                "relevance_score": relevance_score,
                "word_overlap": overlap,
                "content_length": len(content_words),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Content analysis skill failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _answer_formatting_skill(self, answer: str, sources: list, format_type: str = "standard") -> Dict[str, Any]:
        """答案格式化技能"""
        try:
            formatted_answer = answer.strip()
            
            if format_type == "with_sources":
                if sources:
                    formatted_answer += "\n\n参考资料："
                    for i, source in enumerate(sources[:3], 1):
                        preview = source.get('content_preview', '')[:100] + '...'
                        formatted_answer += f"\n[{i}] {preview}"
            
            elif format_type == "markdown":
                formatted_answer = f"**答案：**\n\n{answer}"
                if sources:
                    formatted_answer += "\n\n**参考资料：**"
                    for i, source in enumerate(sources[:3], 1):
                        preview = source.get('content_preview', '')[:100] + '...'
                        formatted_answer += f"\n{i}. {preview}"
            
            return {
                "formatted_answer": formatted_answer,
                "format_type": format_type,
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Answer formatting skill failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _confidence_scoring_skill(self, answer: str, sources: list, query: str) -> Dict[str, Any]:
        """置信度评分技能"""
        try:
            score_factors = []
            
            # 基于源文档数量
            source_count_score = min(len(sources) / 3.0, 1.0) if sources else 0.0
            score_factors.append(source_count_score * 0.3)
            
            # 基于答案长度（过短可能不够完整）
            length_score = min(len(answer) / 200.0, 1.0) if answer else 0.0
            score_factors.append(length_score * 0.2)
            
            # 基于关键词匹配
            if sources:
                avg_relevance = sum(
                    source.get('relevance_score', 0) for source in sources
                ) / len(sources)
                score_factors.append(avg_relevance * 0.5)
            else:
                score_factors.append(0.0)
            
            # 计算综合置信度
            confidence = sum(score_factors)
            confidence = max(0.0, min(1.0, confidence))
            
            return {
                "confidence": confidence,
                "factors": {
                    "source_count": source_count_score,
                    "length": length_score,
                    "relevance": avg_relevance if sources else 0.0
                },
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Confidence scoring skill failed: {e}")
            return {"success": False, "error": str(e)}
    
    def register_skill(self, skill: AgentSkill):
        """注册新技能"""
        self.skills[skill.name] = skill
        logger.info(f"Registered skill: {skill.name}")
    
    def unregister_skill(self, name: str) -> bool:
        """注销技能"""
        if name in self.skills:
            del self.skills[name]
            logger.info(f"Unregistered skill: {name}")
            return True
        return False
    
    def get_skill(self, name: str) -> Optional[AgentSkill]:
        """获取技能"""
        return self.skills.get(name)
    
    def list_skills(self, skill_type: Optional[SkillType] = None) -> List[str]:
        """列出技能"""
        if skill_type:
            return [name for name, skill in self.skills.items() 
                   if skill.skill_type == skill_type and skill.enabled]
        else:
            return [name for name, skill in self.skills.items() if skill.enabled]
    
    async def execute_skill(self, name: str, **kwargs) -> Dict[str, Any]:
        """执行技能"""
        skill = self.get_skill(name)
        if not skill:
            return {"success": False, "error": f"Skill '{name}' not found"}
        
        if not skill.enabled:
            return {"success": False, "error": f"Skill '{name}' is disabled"}
        
        try:
            result = await skill.function(**kwargs)
            return result
        except Exception as e:
            logger.error(f"Error executing skill '{name}': {e}")
            return {"success": False, "error": str(e)}
    
    def enable_skill(self, name: str) -> bool:
        """启用技能"""
        skill = self.get_skill(name)
        if skill:
            skill.enabled = True
            logger.info(f"Enabled skill: {name}")
            return True
        return False
    
    def disable_skill(self, name: str) -> bool:
        """禁用技能"""
        skill = self.get_skill(name)
        if skill:
            skill.enabled = False
            logger.info(f"Disabled skill: {name}")
            return True
        return False


# 全局实例
skill_manager = SkillManager()


def get_skill_manager() -> SkillManager:
    """获取全局技能管理器实例"""
    return skill_manager