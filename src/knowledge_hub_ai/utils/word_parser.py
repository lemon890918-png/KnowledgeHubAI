"""Word文档解析器"""

import asyncio
from typing import List, Dict, Any
from docx import Document
import logging
from uuid import uuid4

from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class WordParser(BaseDocumentParser):
    """Word文档解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
        self.extract_tables = kwargs.get('extract_tables', True)
        self.preserve_formatting = kwargs.get('preserve_formatting', True)
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析Word文件"""
        try:
            # 异步读取Word文档
            loop = asyncio.get_event_loop()
            doc = await loop.run_in_executor(None, lambda: Document(file_path))
            
            # 提取文本内容
            text_content = ""
            metadata = {}
            
            # 提取核心属性
            core_props = doc.core_properties
            if core_props:
                metadata.update({
                    'title': core_props.title or '',
                    'author': core_props.author or '',
                    'subject': core_props.subject or '',
                    'keywords': core_props.keywords or '',
                    'created': str(core_props.created) if core_props.created else '',
                    'modified': str(core_props.modified) if core_props.modified else ''
                })
            
            # 提取段落文本
            paragraphs = []
            for i, paragraph in enumerate(doc.paragraphs):
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)
            
            text_content = '\n'.join(paragraphs)
            
            # 提取表格内容（如果启用）
            tables_content = []
            if self.extract_tables:
                for table_num, table in enumerate(doc.tables, 1):
                    table_text = f"\n[表格 {table_num}]\n"
                    for row in table.rows:
                        row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                        if row_text:
                            table_text += row_text + "\n"
                    if len(table_text) > 20:  # 只保留有意义的表格
                        tables_content.append(table_text)
                        metadata[f'table_{table_num}'] = {
                            'rows': len(table.rows),
                            'columns': len(table.columns) if table.rows else 0
                        }
            
            if tables_content:
                text_content += '\n' + '\n'.join(tables_content)
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 创建文档块
            chunks = self._create_chunks(
                text_content,
                document_id,
                {'file_type': 'docx', 'paragraphs': len(doc.paragraphs), 'tables': len(doc.tables)}
            )
            
            logger.info(f"Parsed Word document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=text_content,
                chunks=chunks,
                metadata=metadata,
                file_type='docx'
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Word file {file_path}: {e}")
            raise Exception(f"Word parsing failed: {e}")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.docx']

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.docx'], WordParser)