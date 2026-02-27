"""PPT文档解析器"""

import asyncio
from typing import List, Dict, Any
from pptx import Presentation
import logging
from uuid import uuid4

from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class PPTParser(BaseDocumentParser):
    """PPT文档解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
        self.extract_notes = kwargs.get('extract_notes', True)
        self.include_slide_numbers = kwargs.get('include_slide_numbers', True)
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析PPT文件"""
        try:
            # 异步读取PPT文档
            loop = asyncio.get_event_loop()
            prs = await loop.run_in_executor(None, lambda: Presentation(file_path))
            
            # 提取文本内容
            slides_content = []
            metadata = {
                'slides_count': len(prs.slides),
                'slide_layouts': []
            }
            
            # 提取每张幻灯片的内容
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_content = ""
                
                # 添加幻灯片编号
                if self.include_slide_numbers:
                    slide_content += f"[幻灯片 {slide_num}]\n"
                
                # 提取幻灯片标题
                if slide.shapes.title:
                    title_text = slide.shapes.title.text.strip()
                    if title_text:
                        slide_content += f"标题: {title_text}\n"
                        metadata[f'slide_{slide_num}_title'] = title_text
                
                # 提取幻灯片正文内容
                body_text = []
                for shape in slide.shapes:
                    if shape.has_text_frame and not shape == slide.shapes.title:
                        text = shape.text_frame.text.strip()
                        if text:
                            body_text.append(text)
                
                if body_text:
                    slide_content += "\n".join(body_text) + "\n"
                
                # 提取备注内容
                if self.extract_notes and slide.has_notes_slide:
                    notes_text = slide.notes_slide.notes_text_frame.text.strip()
                    if notes_text:
                        slide_content += f"\n备注: {notes_text}\n"
                        metadata[f'slide_{slide_num}_notes'] = True
                
                if slide_content.strip():
                    slides_content.append(slide_content.strip())
                
                # 记录幻灯片布局信息
                layout_name = slide.slide_layout.name if slide.slide_layout else "Unknown"
                metadata['slide_layouts'].append(layout_name)
            
            text_content = '\n\n'.join(slides_content)
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 创建文档块
            chunks = self._create_chunks(
                text_content,
                document_id,
                {'file_type': 'pptx', 'slides': len(prs.slides)}
            )
            
            logger.info(f"Parsed PPT document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=text_content,
                chunks=chunks,
                metadata=metadata,
                file_type='pptx'
            )
            
        except Exception as e:
            logger.error(f"Failed to parse PPT file {file_path}: {e}")
            raise Exception(f"PPT parsing failed: {e}")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.pptx']

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.pptx'], PPTParser)