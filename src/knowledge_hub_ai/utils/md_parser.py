"""Markdown文档解析器"""

import asyncio
from typing import List, Dict, Any
from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

class MarkdownParser(BaseDocumentParser):
    """Markdown文档解析器"""
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.md']
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析Markdown文件"""
        try:
            # 异步读取文件
            loop = asyncio.get_event_loop()
            with open(file_path, 'r', encoding='utf-8') as f:
                content = await loop.run_in_executor(None, f.read)
            
            # 生成文档ID
            import hashlib
            document_id = f"doc_{hashlib.md5(content.encode()).hexdigest()[:8]}"
            
            # 创建chunks（简单按段落分割）
            chunks = self._create_chunks(content, document_id, {'file_type': 'markdown'})
            
            return ParsedDocument(
                document_id=document_id,
                content=content,
                chunks=chunks,
                metadata={
                    'file_path': file_path,
                    'file_type': 'markdown',
                    'total_chunks': len(chunks)
                }
            )
            
        except Exception as e:
            raise Exception(f"Failed to parse markdown file {file_path}: {e}")
    
    def _create_chunks(self, content: str, document_id: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """创建文档块"""
        chunks = []
        lines = content.split('\n')
        current_chunk = []
        chunk_index = 0
        
        for line in lines:
            if line.strip():
                current_chunk.append(line)
            
            # 每20行或遇到标题时创建一个chunk
            if len(current_chunk) >= 20 or (line.strip().startswith('#') and current_chunk):
                if current_chunk:
                    chunk_content = '\n'.join(current_chunk)
                    chunk_id = f"{document_id}_chunk_{chunk_index}"
                    
                    chunks.append(DocumentChunk(
                        chunk_id=chunk_id,
                        content=chunk_content,
                        metadata={**metadata, 'chunk_index': chunk_index}
                    ))
                    
                    chunk_index += 1
                    current_chunk = [line] if line.strip().startswith('#') else []
        
        # 处理剩余内容
        if current_chunk:
            chunk_content = '\n'.join(current_chunk)
            chunk_id = f"{document_id}_chunk_{chunk_index}"
            
            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                content=chunk_content,
                metadata={**metadata, 'chunk_index': chunk_index}
            ))
        
        return chunks

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.md'], MarkdownParser)