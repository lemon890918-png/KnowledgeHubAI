"""Excel文档解析器"""

import asyncio
from typing import List, Dict, Any
import pandas as pd
import logging
from uuid import uuid4

from .document_parser import BaseDocumentParser, ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class ExcelParser(BaseDocumentParser):
    """Excel文档解析器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, **kwargs):
        super().__init__(chunk_size, chunk_overlap)
        self.read_all_sheets = kwargs.get('read_all_sheets', True)
        self.max_rows_per_sheet = kwargs.get('max_rows_per_sheet', 1000)
        self.include_header = kwargs.get('include_header', True)
    
    async def parse(self, file_path: str, **kwargs) -> ParsedDocument:
        """解析Excel文件"""
        try:
            # 异步读取Excel文件
            loop = asyncio.get_event_loop()
            
            # 读取所有工作表信息
            sheet_names = await loop.run_in_executor(
                None, 
                lambda: pd.ExcelFile(file_path).sheet_names
            )
            
            text_content = ""
            metadata = {
                'sheets_count': len(sheet_names),
                'sheet_names': sheet_names
            }
            
            sheets_content = []
            
            # 读取每个工作表
            for sheet_name in sheet_names:
                try:
                    # 读取工作表数据
                    df = await loop.run_in_executor(
                        None,
                        lambda: pd.read_excel(
                            file_path, 
                            sheet_name=sheet_name,
                            nrows=self.max_rows_per_sheet
                        )
                    )
                    
                    if not df.empty:
                        sheet_content = f"[工作表: {sheet_name}]\n"
                        
                        # 添加列名信息
                        if self.include_header:
                            sheet_content += "列名: " + ", ".join(df.columns.astype(str)) + "\n"
                        
                        # 转换为文本格式
                        sheet_text = df.to_string(index=False, max_rows=self.max_rows_per_sheet)
                        sheet_content += sheet_text
                        
                        sheets_content.append(sheet_content)
                        
                        # 记录工作表元数据
                        metadata[f'sheet_{sheet_name}'] = {
                            'rows': len(df),
                            'columns': len(df.columns),
                            'column_names': df.columns.tolist()
                        }
                        
                except Exception as e:
                    logger.warning(f"Failed to parse sheet '{sheet_name}': {e}")
                    continue
            
            text_content = '\n\n'.join(sheets_content)
            
            # 生成文档ID
            document_id = str(uuid4())
            
            # 从文件路径提取文件名
            import os
            filename = os.path.basename(file_path)
            
            # 创建文档块
            chunks = self._create_chunks(
                text_content,
                document_id,
                {'file_type': 'xlsx', 'sheets': len(sheet_names)}
            )
            
            logger.info(f"Parsed Excel document: {filename}, {len(chunks)} chunks")
            
            return ParsedDocument(
                document_id=document_id,
                filename=filename,
                content=text_content,
                chunks=chunks,
                metadata=metadata,
                file_type='xlsx'
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Excel file {file_path}: {e}")
            raise Exception(f"Excel parsing failed: {e}")
    
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return ['.xlsx', '.xls']

# 注册解析器
from .document_parser import DocumentParserFactory
DocumentParserFactory.register(['.xlsx', '.xls'], ExcelParser)