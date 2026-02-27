"""LangGraph工作流编排器"""

from typing import Dict, Any, Callable, List
import asyncio
import time
import logging
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import RAGState, WorkflowState
from ..nodes import QuestionClassifierNode, RelevanceFilterNode
from ..providers.llm_manager import get_llm_manager
from ..providers.embedding_manager import get_embedding_manager
from ..providers.vector_store_manager import get_vector_store_manager
from ..providers.rerank_manager import get_rerank_manager
from ..services import get_es_service
from ..config.settings import get_settings
from ..utils.document_parser import DocumentParserFactory

logger = logging.getLogger(__name__)


class RAGWorkflow:
    """RAG工作流编排器"""
    
    def __init__(self):
        self.settings = get_settings()
        self.workflow = self._build_workflow()
        self.checkpointer = MemorySaver()
        
    def _build_workflow(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(RAGState)
        
        # 添加节点
        workflow.add_node("classify_question", self._classify_question_node)
        workflow.add_node("parse_documents", self._parse_documents_node)
        workflow.add_node("process_documents", self._process_documents_node)  # 新增：文档处理节点
        workflow.add_node("retrieve_documents", self._retrieve_documents_node)
        workflow.add_node("filter_relevance", self._filter_relevance_node)
        workflow.add_node("rerank_documents", self._rerank_documents_node)
        workflow.add_node("generate_answer", self._generate_answer_node)
        workflow.add_node("store_qa_pair", self._store_qa_pair_node)
        workflow.add_node("error_handler", self._error_handler_node)
        
        # 设置入口点
        workflow.set_entry_point("classify_question")
        
        # 添加条件边（根据是否有上传文件决定路径）
        workflow.add_conditional_edges(
            "classify_question",
            self._check_has_documents,
            {
                True: "parse_documents",
                False: "retrieve_documents"
            }
        )
        
        # 添加其他边
        workflow.add_edge("parse_documents", "process_documents")  # 文档解析后进行处理
        workflow.add_edge("process_documents", "retrieve_documents")  # 处理完成后可以检索
        workflow.add_edge("retrieve_documents", "filter_relevance")
        workflow.add_edge("filter_relevance", "rerank_documents")
        workflow.add_edge("rerank_documents", "generate_answer")
        workflow.add_edge("generate_answer", "store_qa_pair")
        workflow.add_edge("store_qa_pair", END)
        
        return workflow
    
    async def _classify_question_node(self, state: RAGState) -> RAGState:
        """问题分类节点"""
        start_time = time.time()
        
        try:
            classifier = QuestionClassifierNode()
            # 直接调用分类器而不是通过字典传递
            classification_result = await classifier.classify(state.question)
            
            # 更新状态
            state.classification = classification_result.get('classification', 'simple')
            state.target_model = classification_result.get('target_model', 'flash')
            state.classification_confidence = classification_result.get('confidence', 0.0)
            
            state.node_timestamps['classify_question'] = time.time() - start_time
            logger.info(f"Question classified as {state.classification}")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in question classification: {e}")
            state.error = f"Classification failed: {str(e)}"
            state.error_details = {"node": "classify_question", "error": str(e)}
            return state
    
    async def _parse_documents_node(self, state: RAGState) -> RAGState:
        """文档解析节点"""
        start_time = time.time()
        
        try:
            parsed_documents = []
            document_chunks = []
            faq_pairs = []  # 用于存储FAQ问答对
            
            for file_path in state.uploaded_files:
                try:
                    # 获取文件扩展名
                    import os
                    file_ext = os.path.splitext(file_path)[1].lower()
                    
                    # 获取对应的解析器类
                    parser_cls = DocumentParserFactory.get_parser(file_ext)
                    if not parser_cls:
                        logger.warning(f"No parser found for extension: {file_ext}")
                        continue
                    
                    # 创建解析器实例
                    parser = parser_cls()
                    
                    # 解析文档
                    parsed_doc = await parser.parse(file_path)
                    parsed_documents.append({
                        'document_id': parsed_doc.document_id,
                        'filename': parsed_doc.filename,
                        'content': parsed_doc.content,
                        'file_type': parsed_doc.file_type,
                        'metadata': parsed_doc.metadata
                    })
                    
                    # 处理文档块
                    for chunk in parsed_doc.chunks:
                        chunk_metadata = chunk.metadata.copy()
                        # 合并文档级别的metadata
                        if hasattr(state, 'metadata') and state.metadata:
                            chunk_metadata.update(state.metadata)
                        
                        document_chunks.append({
                            'chunk_id': chunk.chunk_id,
                            'document_id': chunk.document_id,
                            'content': chunk.content,
                            'metadata': chunk_metadata
                        })
                        
                    # 如果是FAQ文档，提取问答对
                    if getattr(state, 'is_faq', False):
                        # 注意：这里应该遍历所有chunks而不是只用最后一个chunk
                        for chunk in parsed_doc.chunks:
                            faq_pairs.extend(self._extract_faq_pairs(chunk.content, parsed_doc.document_id))
                        
                except Exception as e:
                    logger.error(f"Failed to parse document {file_path}: {e}")
                    continue
            
            # 一次性更新所有状态字段
            updates = {
                'parsed_documents': parsed_documents,
                'document_chunks': document_chunks,
                'faq_pairs': faq_pairs,
                'node_timestamps': {**state.node_timestamps, 'parse_documents': time.time() - start_time}
            }
            
            # 更新状态
            for key, value in updates.items():
                setattr(state, key, value)
            
            logger.info(f"Parsed {len(parsed_documents)} documents into {len(document_chunks)} chunks")
            if faq_pairs:
                logger.info(f"Extracted {len(faq_pairs)} FAQ pairs")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in document parsing: {e}")
            state.error = f"Document parsing failed: {str(e)}"
            state.error_details = {"node": "parse_documents", "error": str(e)}
            return state
    
    async def _process_documents_node(self, state: RAGState) -> RAGState:
        """文档处理节点 - 向量化并存储文档块"""
        start_time = time.time()
        
        try:
            if not state.document_chunks:
                logger.info("No document chunks to process")
                state.node_timestamps['process_documents'] = time.time() - start_time
                return state
            
            # 获取embedding提供者
            embedding_manager = get_embedding_manager()
            embedding_provider = await embedding_manager.get_provider()
            
            # 获取向量存储提供者
            vector_store_manager = get_vector_store_manager()
            vector_store = await vector_store_manager.get_provider()
            
            # 批量向量化文档块
            processed_chunks = []
            vector_documents = []
            
            for chunk_data in state.document_chunks:
                try:
                    # 向量化chunk内容
                    embedding = await embedding_provider.embed_text(chunk_data['content'])
                    
                    # 创建向量文档对象
                    from ..providers.base import VectorDocument
                    vector_doc = VectorDocument(
                        id=chunk_data['chunk_id'],
                        content=chunk_data['content'],
                        embedding=embedding,
                        metadata=chunk_data['metadata'],
                        collection=state.collection_name
                    )
                    
                    vector_documents.append(vector_doc)
                    processed_chunks.append(chunk_data)
                    
                except Exception as e:
                    logger.warning(f"Failed to process chunk {chunk_data['chunk_id']}: {e}")
                    continue
            
            # 批量存储到向量库
            if vector_documents:
                try:
                    stored_ids = await vector_store.add_documents(
                        documents=vector_documents,
                        collection_name=state.collection_name
                    )
                    logger.info(f"Stored {len(stored_ids)} document chunks to vector store")
                except Exception as e:
                    logger.error(f"Failed to store documents to vector store: {e}")
                    # 存储失败不影响流程继续
            
            # 更新状态
            state.processed_chunks = processed_chunks
            state.node_timestamps['process_documents'] = time.time() - start_time
            
            logger.info(f"Processed {len(processed_chunks)} document chunks")
            return state
            
        except Exception as e:
            logger.error(f"Error in document processing: {e}")
            state.error = f"Document processing failed: {str(e)}"
            state.error_details = {"node": "process_documents", "error": str(e)}
            return state
    
    async def _retrieve_documents_node(self, state: RAGState) -> RAGState:
        """文档检索节点"""
        start_time = time.time()
        
        try:
            # 向量化问题
            embedding_manager = get_embedding_manager()
            embedding_provider = await embedding_manager.get_provider()
            question_embedding = await embedding_provider.embed_text(state.question)
            
            # 检索相关文档
            vector_store_manager = get_vector_store_manager()
            vector_store = await vector_store_manager.get_provider()
            
            retrieval_config = self.settings.qa_pipeline.retrieval
            
            # 准备检索参数，包括metadata过滤
            search_params = {
                "query_embedding": question_embedding,
                "collection_name": state.collection_name,
                "top_k": retrieval_config.get('top_k', 5)
            }
            
            # 添加metadata过滤条件
            if hasattr(state, 'metadata_filter') and state.metadata_filter:
                search_params["metadata_filter"] = state.metadata_filter
            
            search_result = await vector_store.search(**search_params)
            
            # 转换检索结果
            retrieved_docs = []
            scores = []
            distances = []
            
            for i, doc in enumerate(search_result.documents):
                retrieved_docs.append({
                    'id': doc.id,
                    'content': doc.content,
                    'metadata': doc.metadata,
                    'collection': doc.collection
                })
                scores.append(search_result.scores[i])
                distances.append(search_result.distances[i])
            
            state.retrieved_documents = retrieved_docs
            state.retrieval_scores = scores
            state.retrieval_distances = distances
            
            state.node_timestamps['retrieve_documents'] = time.time() - start_time
            logger.info(f"Retrieved {len(retrieved_docs)} documents")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in document retrieval: {e}")
            state.error = f"Document retrieval failed: {str(e)}"
            state.error_details = {"node": "retrieve_documents", "error": str(e)}
            return state
    
    async def _filter_relevance_node(self, state: RAGState) -> RAGState:
        """相关性过滤节点"""
        start_time = time.time()
        
        try:
            filter_node = RelevanceFilterNode()
            result_state = await filter_node({
                'question': state.question,
                'retrieved_documents': state.retrieved_documents
            })
            
            state.filtered_documents = result_state.get('filtered_documents', [])
            state.relevance_scores = result_state.get('relevance_scores', [])
            state.filter_stats = result_state.get('filter_stats', {})
            
            state.node_timestamps['filter_relevance'] = time.time() - start_time
            logger.info(f"Filtered documents: {len(state.retrieved_documents)} -> {len(state.filtered_documents)}")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in relevance filtering: {e}")
            # 出错时不过滤，直接使用原始检索结果
            state.filtered_documents = state.retrieved_documents
            state.filter_stats = {"error": str(e)}
            return state
    
    async def _rerank_documents_node(self, state: RAGState) -> RAGState:
        """文档重排序节点"""
        start_time = time.time()
        
        try:
            if not state.filtered_documents:
                state.reranked_documents = []
                state.rerank_scores = []
                return state
            
            # 准备重排序输入
            documents_content = [doc['content'] for doc in state.filtered_documents]
            
            # 执行重排序
            rerank_manager = get_rerank_manager()
            rerank_provider = await rerank_manager.get_provider()
            
            rerank_config = self.settings.models.rerank
            rerank_result = await rerank_provider.rerank(
                query=state.question,
                documents=documents_content,
                top_k=rerank_config.get('top_k', 10)
            )
            
            # 重建重排序后的文档列表
            reranked_docs = []
            for i, (doc_idx, score) in enumerate(zip(rerank_result.indices, rerank_result.scores)):
                original_doc = state.filtered_documents[doc_idx]
                reranked_doc = original_doc.copy()
                reranked_doc['rerank_score'] = score
                reranked_doc['rerank_rank'] = i
                reranked_docs.append(reranked_doc)
            
            state.reranked_documents = reranked_docs
            # 转换numpy类型为Python原生类型以避免序列化问题
            state.rerank_scores = [float(score) for score in rerank_result.scores]
            
            state.node_timestamps['rerank_documents'] = time.time() - start_time
            logger.info(f"Reranked {len(reranked_docs)} documents")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in document reranking: {e}")
            # 出错时使用过滤后的文档
            state.reranked_documents = state.filtered_documents
            state.rerank_scores = [0.0] * len(state.filtered_documents)  # Python float类型
            return state
    
    async def _generate_answer_node(self, state: RAGState) -> RAGState:
        """答案生成节点"""
        start_time = time.time()
        
        try:
            # 准备上下文
            context_docs = state.reranked_documents or state.filtered_documents or state.retrieved_documents
            
            if not context_docs:
                # 没有相关文档，生成默认回答
                state.answer = "抱歉，我没有找到相关的知识来回答您的问题。"
                state.answer_sources = []
                state.answer_confidence = 0.0
                return state
            
            # 构造提示词
            context_text = "\n\n".join([
                f"文档 {i+1}:\n{doc['content']}" 
                for i, doc in enumerate(context_docs[:5])  # 限制上下文长度
            ])
            
            prompt = self._build_qa_prompt(state.question, context_text)
            
            # 获取合适的LLM提供者
            llm_manager = get_llm_manager()
            if state.classification:
                provider = await llm_manager.get_smart_provider(state.classification)
            else:
                provider = await llm_manager.get_provider()
            
            # 生成答案
            if state.stream_response:
                # 流式响应
                stream_gen = provider.stream_generate(
                    prompt=prompt,
                    temperature=0.7,
                    max_tokens=1024
                )
                state.stream_generator = stream_gen
                # 对于流式响应，我们稍后处理
            else:
                # 普通响应
                response = await provider.generate(
                    prompt=prompt,
                    temperature=0.7,
                    max_tokens=1024
                )
                
                state.answer = response.content
                state.usage_stats = response.usage or {}
                            
                # 调试日志：确认答案已生成
                logger.info(f"Generated answer length: {len(state.answer) if state.answer else 0}")
                logger.info(f"Answer preview: {state.answer[:100] if state.answer else 'None'}")
            
            # 记录答案来源（增强版：支持chunk级别追踪和高亮标记）
            sources = []
            for i, doc in enumerate(context_docs[:3]):  # 只记录前3个来源
                # 提取chunk_id信息
                chunk_id = doc.get('metadata', {}).get('chunk_id', '')
                
                # 生成内容预览
                content_preview = doc['content'][:100] + '...' if len(doc['content']) > 100 else doc['content']
                
                # 实现高亮标记
                highlighted_content, highlight_positions = self._highlight_used_content(
                    doc['content'], 
                    state.answer
                )
                
                sources.append({
                    'document_id': doc.get('id', ''),
                    'chunk_id': chunk_id,
                    'content_preview': content_preview,
                    'highlighted_content': highlighted_content,
                    'relevance_score': doc.get('rerank_score', doc.get('similarity_score', 0.0)),
                    'rank': i + 1,
                    'highlight_positions': highlight_positions
                })
            
            state.answer_sources = sources
            
            # 计算置信度（基于检索质量和文档数量）
            retrieval_quality = len(context_docs) / max(len(state.retrieved_documents), 1)
            state.answer_confidence = min(0.95, retrieval_quality * 0.8 + 0.2)
            
            state.node_timestamps['generate_answer'] = time.time() - start_time
            logger.info("Answer generated successfully")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in answer generation: {e}")
            state.error = f"Answer generation failed: {str(e)}"
            state.error_details = {"node": "generate_answer", "error": str(e)}
            return state
    
    async def _store_qa_pair_node(self, state: RAGState) -> RAGState:
        """存储QA对节点"""
        start_time = time.time()
        
        try:
            # 判断存储位置
            is_faq = getattr(state, 'is_faq', False)
            
            if is_faq and hasattr(state, 'faq_pairs') and state.faq_pairs:
                # 存储FAQ到Elasticsearch
                es_service = get_es_service()
                if not es_service.is_initialized:
                    await es_service.initialize()
                
                # 存储提取的FAQ问答对
                for faq_pair in state.faq_pairs:
                    await es_service.store_qa_pair(
                        question=faq_pair['question'],
                        answer=faq_pair['answer'],
                        collection=state.collection_name,
                        confidence=0.9,  # FAQ通常置信度较高
                        metadata={
                            'document_id': faq_pair['document_id'],
                            'source': faq_pair['source'],
                            'type': 'faq_extracted'
                        }
                    )
                
                logger.info(f"Stored {len(state.faq_pairs)} FAQ pairs to Elasticsearch")
                
            elif state.answer and state.answer_sources:
                # 存储普通QA对到Elasticsearch
                es_service = get_es_service()
                if not es_service.is_initialized:
                    await es_service.initialize()
                
                await es_service.store_qa_pair(
                    question=state.question,
                    answer=state.answer,
                    collection=state.collection_name,
                    confidence=state.answer_confidence,
                    metadata={
                        'sources': state.answer_sources,
                        'classification': state.classification,
                        'target_model': state.target_model
                    }
                )
                
                logger.debug("QA pair stored to Elasticsearch")
            
            state.node_timestamps['store_qa_pair'] = time.time() - start_time
            return state
            
        except Exception as e:
            logger.warning(f"Failed to store QA pair: {e}")
            # 存储失败不影响主要流程
            return state
    
    async def _error_handler_node(self, state: RAGState) -> RAGState:
        """错误处理节点"""
        logger.error(f"Workflow error: {state.error}")
        state.node_timestamps['error_handler'] = time.time()
        return state
    
    def _check_has_documents(self, state: RAGState) -> bool:
        """检查是否有待处理的文档"""
        return bool(state.uploaded_files)
    
    def _check_error(self, state: RAGState) -> str:
        """检查是否有错误"""
        return "error" if state.error else "continue"
    
    def _build_qa_prompt(self, question: str, context: str) -> str:
        """构建问答提示词"""
        return f"""
基于以下文档内容回答问题。请确保答案准确、简洁，并基于提供的文档内容。

文档内容：
{context}

问题：{question}

请回答：
""".strip()
    
    def _extract_faq_pairs(self, content: str, document_id: str) -> List[Dict[str, str]]:
        """从文档内容中提取FAQ问答对"""
        faq_pairs = []
        
        # 简单的FAQ模式匹配
        import re
        
        # 匹配常见FAQ格式
        patterns = [
            r"(?:问|Q|问题)[:：]\s*(.+?)\s*(?:答|A|答案)[:：]\s*(.+?)(?=\n\s*(?:问|Q|问题)|$)",
            r"(?:Q[:：]\s*(.+?)\nA[:：]\s*(.+?))(?=\n\s*Q|$)",
            r"(?:问题[:：]\s*(.+?)\n答案[:：]\s*(.+?))(?=\n\s*问题|$)"
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, content, re.DOTALL | re.IGNORECASE)
            for match in matches:
                question = match.group(1).strip()
                answer = match.group(2).strip()
                if question and answer and len(question) > 5 and len(answer) > 10:
                    faq_pairs.append({
                        'question': question,
                        'answer': answer,
                        'document_id': document_id,
                        'source': 'extracted'
                    })
        
        # 如果没有匹配到标准格式，尝试按段落分割
        if not faq_pairs and len(content) > 100:
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            for i in range(0, len(paragraphs) - 1, 2):
                if i + 1 < len(paragraphs):
                    question_para = paragraphs[i]
                    answer_para = paragraphs[i + 1]
                    # 简单启发式判断是否可能是问答对
                    if (len(question_para) > 10 and len(answer_para) > 20 and 
                        ('?' in question_para or '？' in question_para or 
                         any(word in question_para for word in ['什么', '如何', '为什么', '是否']))):
                        faq_pairs.append({
                            'question': question_para,
                            'answer': answer_para,
                            'document_id': document_id,
                            'source': 'paragraph_split'
                        })
        
        logger.debug(f"Extracted {len(faq_pairs)} FAQ pairs from document {document_id}")
        return faq_pairs
    
    def _highlight_used_content(self, chunk_content: str, answer: str) -> tuple[str, List[tuple]]:
        """高亮标记被模型使用的chunk内容片段
        
        Args:
            chunk_content: chunk的完整内容
            answer: 模型生成的答案
            
        Returns:
            tuple: (高亮标记后的内容, 高亮位置列表[(start, end), ...])
        """
        try:
            # 提取答案中的关键短语
            key_phrases = self._extract_key_phrases(answer)
            
            # 在chunk内容中查找这些短语的位置
            highlight_positions = []
            
            # 按长度降序排列，优先匹配长的短语
            key_phrases.sort(key=len, reverse=True)
            
            # 记录已被标记的位置，避免重叠
            marked_ranges = []
            
            for phrase in key_phrases:
                if len(phrase) < 3:  # 忽略太短的短语
                    continue
                    
                # 在chunk中查找短语位置
                start_pos = 0
                while True:
                    pos = chunk_content.find(phrase, start_pos)
                    if pos == -1:
                        break
                    
                    # 检查是否与已标记区域重叠
                    overlap = False
                    for marked_start, marked_end in marked_ranges:
                        # 如果新标记与已标记区域有重叠，则跳过
                        if not (pos + len(phrase) <= marked_start or pos >= marked_end):
                            overlap = True
                            break
                    
                    if not overlap:
                        highlight_positions.append((pos, pos + len(phrase)))
                        marked_ranges.append((pos, pos + len(phrase)))
                        
                    start_pos = pos + 1
                    
                    # 限制每个短语最多匹配2次
                    if len([p for p in highlight_positions if chunk_content[p[0]:p[1]] == phrase]) >= 2:
                        break
            
            # 按位置排序
            highlight_positions.sort()
            
            # 应用高亮标记
            highlighted_content = chunk_content
            offset = 0
            for start, end in highlight_positions:
                adjusted_start = start + offset
                adjusted_end = end + offset
                
                # 插入高亮标记
                highlighted_content = (
                    highlighted_content[:adjusted_start] + 
                    f"<mark>{highlighted_content[adjusted_start:adjusted_end]}</mark>" + 
                    highlighted_content[adjusted_end:]
                )
                
                # 更新偏移量
                offset += len("<mark></mark>")
            
            return highlighted_content, highlight_positions
            
        except Exception as e:
            logger.warning(f"Highlight content failed: {e}")
            # 出错时返回原文和空位置列表
            return chunk_content, []
    
    def _extract_key_phrases(self, text: str) -> List[str]:
        """从文本中提取关键短语用于高亮标记"""
        try:
            import jieba
            import re
            
            # 移除标点符号和多余空格
            # 使用更简单的正则表达式
            clean_text = re.sub(r'[\s\u3000\u00A0\u2000-\u200F\u2028-\u202F\u205F-\u206F\uFEFF\uFFFC\uFFFD\u0021-\u002F\u003A-\u0040\u005B-\u0060\u007B-\u007E\u2000-\u206F\u3000-\u303F\uFF00-\uFFEF]+', ' ', text)
            
            # 使用jieba分词
            words = list(jieba.cut(clean_text))
            
            # 过滤停用词和短词
            stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
            
            key_phrases = []
            i = 0
            while i < len(words):
                # 尝试提取2-4个词的短语
                for length in range(4, 1, -1):  # 从长到短
                    if i + length <= len(words):
                        phrase = ''.join(words[i:i + length])
                        # 过滤条件
                        if (len(phrase) >= 4 and 
                            len(phrase) <= 20 and 
                            phrase not in stop_words and
                            not phrase.isdigit()):
                            key_phrases.append(phrase)
                            i += length - 1  # 跳过已处理的词
                            break
                else:
                    i += 1
            
            # 去重并返回
            return list(set(key_phrases))
            
        except Exception as e:
            logger.warning(f"Extract key phrases failed: {e}")
            # 出错时使用简单的关键词提取方法
            import re
            # 提取中文字符组成的词语
            chinese_words = re.findall(r'[\u4e00-\u9fff]+', text)
            # 过滤掉太短的词
            return [word for word in chinese_words if len(word) >= 2]
    
    async def run(self, initial_state: Dict[str, Any]) -> RAGState:
        """运行工作流"""
        # 过滤掉RAGState不接受的字段
        valid_fields = {field.name for field in RAGState.__dataclass_fields__.values()}
        filtered_initial_state = {k: v for k, v in initial_state.items() if k in valid_fields}
        
        # 创建初始状态
        state = RAGState(**filtered_initial_state)
        
        # 编译工作流
        app = self.workflow.compile(checkpointer=self.checkpointer)
        
        # 添加必要的配置键以满足checkpointer要求
        config = {
            "configurable": {
                "thread_id": "default_thread",
                "checkpoint_ns": "rag_workflow",
                "checkpoint_id": None
            }
        }
        
        # 运行工作流
        final_state_dict = await app.ainvoke(state.to_dict(), config=config)
        
        # 转换回状态对象
        return RAGState.from_dict(final_state_dict)
    
    def get_graph(self):
        """获取工作流图"""
        return self.workflow.get_graph()