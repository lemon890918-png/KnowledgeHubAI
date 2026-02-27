"""相关性过滤节点 - 过滤低相关度的召回内容"""

from typing import Dict, Any, List
import numpy as np
import logging

from ..providers.embedding_manager import get_embedding_manager
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class RelevanceFilterNode:
    """相关性过滤节点 - 根据相关度阈值过滤召回内容"""
    
    def __init__(self):
        self.settings = get_settings()
        self.filter_config = self.settings.qa_pipeline.relevance_filter
        self.enabled = self.filter_config.get('enabled', True)
        self.threshold = self.filter_config.get('threshold', 0.6)
        self.min_results = self.filter_config.get('min_results', 1)
        
    async def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行相关性过滤
        
        Args:
            state: 包含retrieved_documents和question字段的状态字典
            
        Returns:
            更新后的状态，包含filtered_documents字段
        """
        if not self.enabled:
            logger.info("Relevance filter is disabled, passing through all documents")
            return {
                **state,
                'filtered_documents': state.get('retrieved_documents', []),
                'filter_stats': {
                    'enabled': False,
                    'original_count': len(state.get('retrieved_documents', [])),
                    'filtered_count': len(state.get('retrieved_documents', []))
                }
            }
        
        retrieved_docs = state.get('retrieved_documents', [])
        question = state.get('question', '')
        
        if not retrieved_docs:
            logger.info("No documents to filter")
            return {
                **state,
                'filtered_documents': [],
                'filter_stats': {
                    'enabled': True,
                    'original_count': 0,
                    'filtered_count': 0,
                    'threshold': self.threshold
                }
            }
        
        if not question:
            logger.warning("No question provided for relevance filtering")
            return {
                **state,
                'filtered_documents': retrieved_docs,  # 不过滤
                'filter_stats': {
                    'enabled': True,
                    'original_count': len(retrieved_docs),
                    'filtered_count': len(retrieved_docs),
                    'threshold': self.threshold,
                    'warning': 'no_question_provided'
                }
            }
        
        try:
            # 计算问题与文档的相关度
            relevance_scores = await self._calculate_relevance_scores(question, retrieved_docs)
            
            # 应用过滤
            filtered_docs, filtered_scores = self._apply_filter(
                retrieved_docs, 
                relevance_scores
            )
            
            # 确保最少返回结果数
            if len(filtered_docs) < self.min_results and retrieved_docs:
                filtered_docs, filtered_scores = self._ensure_min_results(
                    retrieved_docs, 
                    relevance_scores
                )
            
            filter_stats = {
                'enabled': True,
                'original_count': len(retrieved_docs),
                'filtered_count': len(filtered_docs),
                'threshold': self.threshold,
                'min_results': self.min_results,
                'average_relevance': float(np.mean(relevance_scores)) if relevance_scores else 0.0,
                'max_relevance': float(np.max(relevance_scores)) if relevance_scores else 0.0,
                'min_relevance': float(np.min(relevance_scores)) if relevance_scores else 0.0
            }
            
            logger.info(f"Filtered documents: {len(retrieved_docs)} -> {len(filtered_docs)} "
                       f"(threshold: {self.threshold})")
            
            return {
                **state,
                'filtered_documents': filtered_docs,
                'relevance_scores': filtered_scores,
                'filter_stats': filter_stats
            }
            
        except Exception as e:
            logger.error(f"Error in relevance filtering: {e}")
            # 出错时返回原始文档
            return {
                **state,
                'filtered_documents': retrieved_docs,
                'filter_stats': {
                    'enabled': True,
                    'original_count': len(retrieved_docs),
                    'filtered_count': len(retrieved_docs),
                    'threshold': self.threshold,
                    'error': str(e)
                }
            }
    
    async def _calculate_relevance_scores(self, question: str, documents: List[Dict[str, Any]]) -> List[float]:
        """计算问题与文档的相关度分数"""
        try:
            embedding_manager = get_embedding_manager()
            embedding_provider = await embedding_manager.get_provider()
            
            # 获取问题的embedding
            question_embedding = await embedding_provider.embed_text(question)
            
            # 计算每个文档的相关度
            scores = []
            for doc in documents:
                doc_content = doc.get('content', '')
                if not doc_content:
                    scores.append(0.0)
                    continue
                
                # 获取文档embedding（如果已有）或重新计算
                if 'embedding' in doc and doc['embedding']:
                    doc_embedding = doc['embedding']
                else:
                    doc_embedding = await embedding_provider.embed_text(doc_content)
                
                # 计算余弦相似度
                similarity = self._cosine_similarity(question_embedding, doc_embedding)
                scores.append(similarity)
            
            return scores
            
        except Exception as e:
            logger.warning(f"Failed to calculate relevance scores: {e}")
            # 回退到基于文本的方法
            return await self._calculate_relevance_text_based(question, documents)
    
    async def _calculate_relevance_text_based(self, question: str, documents: List[Dict[str, Any]]) -> List[float]:
        """基于文本的简单相关度计算"""
        try:
            # 简单的关键词匹配方法
            question_words = set(question.lower().split())
            scores = []
            
            for doc in documents:
                doc_content = doc.get('content', '').lower()
                doc_words = set(doc_content.split())
                
                if not doc_words:
                    scores.append(0.0)
                    continue
                
                # 计算Jaccard相似度
                intersection = len(question_words.intersection(doc_words))
                union = len(question_words.union(doc_words))
                jaccard_score = intersection / union if union > 0 else 0.0
                
                # 考虑文档长度的影响（较短文档更容易获得高分）
                length_factor = min(1.0, 100 / len(doc_words)) if len(doc_words) > 0 else 0.0
                
                # 综合得分
                final_score = (jaccard_score * 0.7 + length_factor * 0.3)
                scores.append(final_score)
            
            return scores
            
        except Exception as e:
            logger.error(f"Text-based relevance calculation failed: {e}")
            # 返回默认分数
            return [0.5] * len(documents)
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算两个向量的余弦相似度"""
        vec1_array = np.array(vec1)
        vec2_array = np.array(vec2)
        
        # 计算点积
        dot_product = np.dot(vec1_array, vec2_array)
        
        # 计算模长
        norm1 = np.linalg.norm(vec1_array)
        norm2 = np.linalg.norm(vec2_array)
        
        # 避免除零错误
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def _apply_filter(self, documents: List[Dict[str, Any]], scores: List[float]) -> tuple:
        """应用相关度过滤"""
        filtered_docs = []
        filtered_scores = []
        
        for doc, score in zip(documents, scores):
            if score >= self.threshold:
                filtered_docs.append(doc)
                filtered_scores.append(score)
        
        return filtered_docs, filtered_scores
    
    def _ensure_min_results(self, documents: List[Dict[str, Any]], scores: List[float]) -> tuple:
        """确保返回最少结果数"""
        if len(documents) <= self.min_results:
            return documents, scores
        
        # 按分数排序，取前min_results个
        indexed_scores = list(enumerate(scores))
        sorted_indices = sorted(indexed_scores, key=lambda x: x[1], reverse=True)
        
        top_indices = [idx for idx, _ in sorted_indices[:self.min_results]]
        
        filtered_docs = [documents[i] for i in top_indices]
        filtered_scores = [scores[i] for i in top_indices]
        
        return filtered_docs, filtered_scores