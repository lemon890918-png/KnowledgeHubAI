"""纯文本文件解析器"""

import asyncio
from typing import List, Dict, Any
import logging
from uuid import uuid4

from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class TextParser(BaseDocumentParser):
    """纯文本文件解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
        self.encoding = kwargs.get('encoding', 'utf-8')
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析文本文件"""
        try:
            # 异步读取文本文件
            loop = asyncio.get_event_loop()
            
            content = await loop.run_in_executor(
                None,
                lambda: self._read_text_file(file_path)
            )
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 确定文件类型
            file_ext = os.path.splitext(filename)[1].lower()
            file_type = file_ext[1:] if file_ext else 'txt'
            
            # 创建文档块
            chunks = self._create_chunks(
                content,
                document_id,
                {'file_type': file_type}
            )
            
            logger.info(f"Parsed text document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=content,
                chunks=chunks,
                metadata={'encoding': self.encoding},
                file_type=file_type
            )
            
        except Exception as e:
            logger.error(f"Failed to parse text file {file_path}: {e}")
            raise Exception(f"Text parsing failed: {e}")
    
    def _read_text_file(self, file_path: str) -> str:
        """读取文本文件内容"""
        encodings = [self.encoding, 'utf-8', 'gbk', 'gb2312', 'latin1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                logger.debug(f"Successfully read file with encoding: {encoding}")
                return content
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.error(f"Error reading file with encoding {encoding}: {e}")
                continue
        
        raise Exception(f"Unable to decode file {file_path} with any of the attempted encodings")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.txt', '.md', '.csv', '.log', '.json', '.xml']

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.txt', '.md', '.csv', '.log', '.json', '.xml'], TextParser)