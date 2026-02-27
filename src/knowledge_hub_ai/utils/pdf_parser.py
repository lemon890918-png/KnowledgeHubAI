"""PDF文档解析器"""

import asyncio
from typing import List, Dict, Any
from pypdf import PdfReader
import logging
from uuid import uuid4

from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class PDFParser(BaseDocumentParser):
    """PDF文档解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
        self.extract_images = kwargs.get('extract_images', False)
        self.ocr_enabled = kwargs.get('ocr_enabled', False)
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析PDF文件"""
        try:
            # 异步读取PDF
            loop = asyncio.get_event_loop()
            reader = await loop.run_in_executor(None, lambda: PdfReader(file_path))
            
            # 提取文本内容
            text_content = ""
            metadata = {}
            
            # 获取文档元数据
            if reader.metadata:
                metadata.update({
                    'title': reader.metadata.get('/Title', ''),
                    'author': reader.metadata.get('/Author', ''),
                    'subject': reader.metadata.get('/Subject', ''),
                    'creator': reader.metadata.get('/Creator', ''),
                    'producer': reader.metadata.get('/Producer', ''),
                    'creation_date': str(reader.metadata.get('/CreationDate', '')),
                    'modification_date': str(reader.metadata.get('/ModDate', ''))
                })
            
            # 提取每页文本
            page_texts = []
            for page_num, page in enumerate(reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text.strip():
                        page_texts.append(f"[第{page_num}页]\n{page_text}")
                        
                        # 如果启用了图片提取
                        if self.extract_images:
                            images = page.images
                            if images:
                                metadata[f'page_{page_num}_images'] = len(images)
                                
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {e}")
                    continue
            
            text_content = '\n\n'.join(page_texts)
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 创建文档块
            chunks = self._create_chunks(
                text_content, 
                document_id, 
                {'file_type': 'pdf', 'pages': len(reader.pages)}
            )
            
            logger.info(f"Parsed PDF document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=text_content,
                chunks=chunks,
                metadata=metadata,
                file_type='pdf'
            )
            
        except Exception as e:
            logger.error(f"Failed to parse PDF file {file_path}: {e}")
            raise Exception(f"PDF parsing failed: {e}")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.pdf']

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.pdf'], PDFParser)