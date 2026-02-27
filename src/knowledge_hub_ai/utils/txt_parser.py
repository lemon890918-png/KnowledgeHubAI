"""TXT文档解析器"""

import asyncio
from typing import List
from uuid import uuid4
import logging
from .document_parser import BaseDocumentParser, ParsedDocument

logger = logging.getLogger(__name__)


class TXTParser(BaseDocumentParser):
    """TXT文档解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析TXT文件"""
        try:
            # 异步读取TXT文件
            loop = asyncio.get_event_loop()
            with open(file_path, 'r', encoding='utf-8') as f:
                text_content = await loop.run_in_executor(None, f.read)
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 创建文档块
            chunks = self._create_chunks(
                text_content,
                document_id,
                {'file_type': 'txt'}
            )
            
            logger.info(f"Parsed TXT document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=text_content,
                chunks=chunks,
                metadata={'file_type': 'txt'},
                file_type='txt'
            )
            
        except UnicodeDecodeError:
            # 如果UTF-8解码失败，尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    text_content = f.read()
                
                document_id = str(uuid4())
                import os
                filename = os.path.basename(file_path)
                
                chunks = self._create_chunks(
                    text_content,
                    document_id,
                    {'file_type': 'txt'}
                )
                
                logger.info(f"Parsed TXT document (GBK): {filename}, {len(chunks)} chunks")
                
                return ParsedDocument(
                    document_id=document_id,
                    filename=filename,
                    content=text_content,
                    chunks=chunks,
                    metadata={'file_type': 'txt', 'encoding': 'gbk'},
                    file_type='txt'
                )
                
            except Exception as e2:
                logger.error(f"Failed to parse TXT file {file_path} with both UTF-8 and GBK: {e2}")
                raise Exception(f"TXT parsing failed: {e2}")
                
        except Exception as e:
            logger.error(f"Failed to parse TXT file {file_path}: {e}")
            raise Exception(f"TXT parsing failed: {e}")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.txt']
