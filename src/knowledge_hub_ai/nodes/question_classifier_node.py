"""问题分类节点 - 判断问题复杂度并选择合适的模型"""

from typing import Dict, Any, List
import asyncio
import logging

from ..providers.llm_manager import get_llm_manager
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class QuestionClassifierNode:
    """问题分类节点 - 判断问题是简单还是复杂"""
    
    def __init__(self):
        self.settings = get_settings()
        self.classifier_config = self.settings.qa_pipeline.question_classifier
        self.simple_keywords = self.classifier_config.get('simple_keywords', [])
        self.complex_keywords = self.classifier_config.get('complex_keywords', [])
        self.threshold = self.classifier_config.get('threshold', 0.7)
        
    async def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行问题分类
        
        Args:
            state: 包含question字段的状态字典
            
        Returns:
            更新后的状态，包含classification和target_model字段
        """
        question = state.get('question', '')
        
        if not question:
            logger.warning("Empty question provided for classification")
            return {
                **state,
                'classification': 'simple',
                'target_model': 'flash',
                'classification_confidence': 0.5
            }
        
        try:
            # 方法1: 基于关键词的快速分类
            keyword_classification = self._classify_by_keywords(question)
            
            # 方法2: 使用LLM进行智能分类
            llm_classification = await self._classify_with_llm(question)
            
            # 综合两种方法的结果
            final_classification = self._combine_classifications(
                keyword_classification, 
                llm_classification
            )
            
            # 根据分类结果选择模型
            target_model = 'max' if final_classification['type'] == 'complex' else 'flash'
            
            logger.info(f"Question classified as {final_classification['type']} "
                       f"(confidence: {final_classification['confidence']:.2f}), "
                       f"target model: {target_model}")
            
            return {
                **state,
                'classification': final_classification['type'],
                'target_model': target_model,
                'classification_confidence': final_classification['confidence'],
                'classification_details': final_classification
            }
            
        except Exception as e:
            logger.error(f"Error in question classification: {e}")
            # 出错时默认使用简单模型
            return {
                **state,
                'classification': 'simple',
                'target_model': 'flash',
                'classification_confidence': 0.0,
                'classification_error': str(e)
            }
    
    def _classify_by_keywords(self, question: str) -> Dict[str, Any]:
        """基于关键词进行快速分类"""
        question_lower = question.lower()
        
        simple_matches = sum(1 for keyword in self.simple_keywords 
                           if keyword.lower() in question_lower)
        complex_matches = sum(1 for keyword in self.complex_keywords 
                            if keyword.lower() in question_lower)
        
        total_matches = simple_matches + complex_matches
        
        if total_matches == 0:
            # 没有匹配关键词，返回中等置信度的简单分类
            return {
                'type': 'simple',
                'confidence': 0.6,
                'method': 'keyword',
                'details': {
                    'simple_matches': 0,
                    'complex_matches': 0,
                    'reason': 'no_keywords_matched'
                }
            }
        
        # 计算置信度
        simple_ratio = simple_matches / total_matches
        complex_ratio = complex_matches / total_matches
        
        if simple_ratio > complex_ratio:
            confidence = self.threshold + (simple_ratio - 0.5) * 0.4
            classification_type = 'simple'
        else:
            confidence = self.threshold + (complex_ratio - 0.5) * 0.4
            classification_type = 'complex'
        
        return {
            'type': classification_type,
            'confidence': min(confidence, 0.95),  # 最大置信度95%
            'method': 'keyword',
            'details': {
                'simple_matches': simple_matches,
                'complex_matches': complex_matches,
                'simple_ratio': simple_ratio,
                'complex_ratio': complex_ratio
            }
        }
    
    async def _classify_with_llm(self, question: str) -> Dict[str, Any]:
        """使用LLM进行智能分类"""
        try:
            llm_manager = get_llm_manager()
            provider = await llm_manager.get_provider()
            
            # 构造分类提示词
            prompt = self._build_classification_prompt(question)
            
            response = await provider.generate(
                prompt=prompt,
                temperature=0.1,  # 低温度确保一致性
                max_tokens=200
            )
            
            # 解析LLM响应
            classification_result = self._parse_llm_response(response.content)
            
            return {
                'type': classification_result['type'],
                'confidence': classification_result['confidence'],
                'method': 'llm',
                'details': {
                    'reasoning': classification_result.get('reasoning', ''),
                    'raw_response': response.content
                }
            }
            
        except Exception as e:
            logger.warning(f"LLM classification failed: {e}")
            # LLM失败时返回默认结果
            return {
                'type': 'simple',
                'confidence': 0.3,
                'method': 'llm_failed',
                'details': {
                    'error': str(e)
                }
            }
    
    def _build_classification_prompt(self, question: str) -> str:
        """构建分类提示词"""
        return f"""
请分析以下问题的复杂度，并将其分类为"简单"或"复杂"：

问题：{question}

分类标准：
- 简单问题：事实性询问、定义解释、步骤说明、数值查询等
- 复杂问题：需要分析推理、多因素考虑、比较对比、解决方案设计等

请按照以下JSON格式回复：
{{
    "type": "简单或复杂",
    "confidence": 0.0-1.0之间的数值,
    "reasoning": "分类的理由说明"
}}

只回复JSON格式，不要其他内容。
""".strip()
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """解析LLM响应"""
        try:
            import json
            
            # 尝试直接解析JSON
            if response.strip().startswith('{'):
                result = json.loads(response)
            else:
                # 如果不是JSON格式，尝试提取其中的JSON部分
                import re
                json_match = re.search(r'\{[^}]+\}', response)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    raise ValueError("No JSON found in response")
            
            # 验证必要字段
            classification_type = result.get('type', '').lower()
            if '复杂' in classification_type or 'complex' in classification_type:
                type_result = 'complex'
            else:
                type_result = 'simple'
            
            confidence = float(result.get('confidence', 0.5))
            confidence = max(0.0, min(1.0, confidence))  # 限制在0-1范围内
            
            return {
                'type': type_result,
                'confidence': confidence,
                'reasoning': result.get('reasoning', '')
            }
            
        except Exception as e:
            logger.warning(f"Failed to parse LLM response: {e}")
            # 解析失败时使用启发式方法
            return self._heuristic_parse(response)
    
    def _heuristic_parse(self, response: str) -> Dict[str, Any]:
        """启发式解析LLM响应"""
        response_lower = response.lower()
        
        # 关键词检测
        complex_indicators = ['复杂', 'complex', '分析', '比较', '原因', '影响', '策略', '方案']
        simple_indicators = ['简单', 'simple', '什么', '如何', '哪里', '何时', '多少', '定义']
        
        complex_count = sum(1 for indicator in complex_indicators 
                          if indicator in response_lower)
        simple_count = sum(1 for indicator in simple_indicators 
                         if indicator in response_lower)
        
        if complex_count > simple_count:
            return {
                'type': 'complex',
                'confidence': 0.6,
                'reasoning': 'Based on keyword indicators in LLM response'
            }
        else:
            return {
                'type': 'simple',
                'confidence': 0.6,
                'reasoning': 'Based on keyword indicators in LLM response'
            }
    
    def _combine_classifications(self, keyword_result: Dict[str, Any], 
                               llm_result: Dict[str, Any]) -> Dict[str, Any]:
        """综合多种分类方法的结果"""
        # 如果LLM分类置信度很高，优先使用LLM结果
        if llm_result['confidence'] > 0.8:
            return llm_result
        
        # 如果关键词分类置信度很高，优先使用关键词结果
        if keyword_result['confidence'] > 0.8:
            return keyword_result
        
        # 加权平均置信度
        keyword_weight = 0.4
        llm_weight = 0.6
        
        # 计算加权置信度
        if keyword_result['type'] == llm_result['type']:
            # 类型一致时，置信度相加
            combined_confidence = min(
                keyword_weight * keyword_result['confidence'] + 
                llm_weight * llm_result['confidence'],
                0.95
            )
            final_type = keyword_result['type']
        else:
            # 类型不一致时，选择置信度更高的
            if keyword_result['confidence'] > llm_result['confidence']:
                combined_confidence = keyword_result['confidence'] * 0.7
                final_type = keyword_result['type']
            else:
                combined_confidence = llm_result['confidence'] * 0.7
                final_type = llm_result['type']
        
        return {
            'type': final_type,
            'confidence': combined_confidence,
            'method': 'combined',
            'details': {
                'keyword_result': keyword_result,
                'llm_result': llm_result
            }
        }