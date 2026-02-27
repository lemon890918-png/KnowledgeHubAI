"""文档解析器基类和通用功能"""

import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

# 延迟导入解析器以避免循环导入
# 解析器将在需要时动态导入


@dataclass
class DocumentChunk:
    """文档块数据类"""
    content: str
    chunk_id: str
    document_id: str
    page_number: Optional[int] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ParsedDocument:
    """解析后的文档数据类"""
    document_id: str
    filename: str
    content: str
    chunks: List[DocumentChunk]
    metadata: Dict[str, Any]
    file_type: str


class BaseDocumentParser(ABC):
    """文档解析器抽象基类"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    @abstractmethod
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析文档文件"""
        pass
    
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        pass
    
    def _split_text(self, text: str) -> List[str]:
        """将文本分割成块"""
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            
            # 如果不是最后一块，尝试在句子边界处分割
            if end < len(text):
                # 寻找最近的句子结束符
                sentence_endings = ['. ', '。', '! ', '！', '? ', '？', '\n\n']
                best_split = end
                
                for ending in sentence_endings:
                    split_pos = text.rfind(ending, start, end)
                    if split_pos != -1:
                        best_split = split_pos + len(ending)
                        break
                
                # 如果找不到好的分割点，就在单词边界处分割
                if best_split == end:
                    word_break = text.rfind(' ', start, end)
                    if word_break != -1:
                        best_split = word_break + 1
                
                end = best_split
            
            chunk = text[start:end].strip()
            if chunk:  # 只添加非空块
                chunks.append(chunk)
            
            # 计算下一个块的起始位置（考虑重叠）
            start = max(start + 1, end - self.chunk_overlap)
            
            # 避免无限循环
            if start >= len(text):
                break
                
        return chunks
    
    def _create_chunks(self, content: str, document_id: str, 
                      base_metadata: Dict[str, Any] = None) -> List[DocumentChunk]:
        """创建文档块"""
        text_chunks = self._split_text(content)
        chunks = []
        
        for i, chunk_content in enumerate(text_chunks):
            chunk = DocumentChunk(
                content=chunk_content,
                chunk_id=f"{document_id}_chunk_{i}",
                document_id=document_id,
                metadata=base_metadata.copy() if base_metadata else {}
            )
            chunk.metadata.update({
                "chunk_index": i,
                "total_chunks": len(text_chunks)
            })
            chunks.append(chunk)
        
        return chunks


class DocumentParserFactory:
    """文档解析器工厂"""
    
    _parsers: Dict[str, BaseDocumentParser] = {}
    
    @classmethod
    def register(cls, extensions: List[str], parser_class: type):
        """注册解析器"""
        for ext in extensions:
            cls._parsers[ext.lower()] = parser_class
    
    @classmethod
    def get_parser(cls, file_extension: str) -> Optional[BaseDocumentParser]:
        """获取对应扩展名的解析器"""
        return cls._parsers.get(file_extension.lower())
    
    @classmethod
    def get_supported_extensions(cls) -> List[str]:
        """获取所有支持的扩展名"""
        return list(cls._parsers.keys())

# 延迟注册解析器 - 在首次使用时动态注册
# 这样可以避免循环导入问题

# 解析器注册状态
_parser_registered = False

# 为DocumentParserFactory类添加方法
def _ensure_parsers_registered_factory():
    """确保解析器已注册"""
    global _parser_registered
    if not _parser_registered:
        registered_count = 0
        failed_imports = []
        
        # 逐一尝试导入和注册各个解析器
        try:
            from .pdf_parser import PDFParser
            DocumentParserFactory.register(['.pdf'], PDFParser)
            registered_count += 1
            logger.info("PDF parser registered successfully")
        except ImportError as e:
            failed_imports.append(f"PDF: {e}")
        
        try:
            from .word_parser import WordParser
            DocumentParserFactory.register(['.docx'], WordParser)
            registered_count += 1
            logger.info("Word parser registered successfully")
        except ImportError as e:
            failed_imports.append(f"Word: {e}")
        
        try:
            from .ppt_parser import PPTParser
            DocumentParserFactory.register(['.pptx'], PPTParser)
            registered_count += 1
            logger.info("PPT parser registered successfully")
        except ImportError as e:
            failed_imports.append(f"PPT: {e}")
        
        try:
            from .excel_parser import ExcelParser
            DocumentParserFactory.register(['.xlsx'], ExcelParser)
            registered_count += 1
            logger.info("Excel parser registered successfully")
        except ImportError as e:
            failed_imports.append(f"Excel: {e}")
        
        try:
            from .txt_parser import TXTParser
            DocumentParserFactory.register(['.txt'], TXTParser)
            registered_count += 1
            logger.info("TXT parser registered successfully")
        except ImportError as e:
            failed_imports.append(f"TXT: {e}")
        
        _parser_registered = True
        
        if registered_count > 0:
            logger.info(f"Document parsers registration completed: {registered_count} parsers registered")
            if failed_imports:
                logger.warning(f"Some parsers failed to register: {', '.join(failed_imports)}")
        else:
            logger.error("No document parsers could be registered!")

# 保存原始方法
_original_get_parser = DocumentParserFactory.get_parser

def get_parser_with_registration(file_extension: str) -> Optional[BaseDocumentParser]:
    """获取解析器并确保已注册"""
    _ensure_parsers_registered_factory()
    return _original_get_parser(file_extension)

# 替换原有方法
DocumentParserFactory.get_parser = get_parser_with_registration
DocumentParserFactory._ensure_parsers_registered = _ensure_parsers_registered_factory