#!/usr/bin/env python3
"""
KnowledgeHubAI 命令行工具
提供便捷的命令行接口来使用系统功能
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Optional

import aiohttp
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import print as rprint

from examples.demo import KnowledgeHubDemo


class KnowledgeHubCLI:
    """命令行界面类"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.demo = KnowledgeHubDemo(base_url)
        self.console = Console()
    
    async def health_check(self):
        """健康检查命令"""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
        ) as progress:
            task = progress.add_task("检查系统健康状态...", total=None)
            result = self.demo.health_check()
            progress.update(task, completed=True)
        
        if "error" in result:
            self.console.print(f"[red]❌ 健康检查失败: {result['error']}[/red]")
            return False
        
        self.console.print("[green]✅ 系统健康检查通过[/green]")
        
        # 显示详细信息
        table = Table(title="系统组件状态")
        table.add_column("组件", style="cyan")
        table.add_column("状态", style="green")
        
        for component, status in result.get("components", {}).items():
            table.add_row(component, status)
        
        self.console.print(table)
        return True
    
    async def upload_document(self, file_path: str, collection: str = "default"):
        """上传文档命令"""
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            self.console.print(f"[red]❌ 文件不存在: {file_path}[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
        ) as progress:
            task = progress.add_task(f"上传文档 {file_path_obj.name}...", total=None)
            result = self.demo.upload_document(str(file_path_obj), collection)
            progress.update(task, completed=True)
        
        if "error" in result:
            self.console.print(f"[red]❌ 上传失败: {result['error']}[/red]")
            return
        
        self.console.print("[green]✅ 文档上传成功[/green]")
        self.console.print(Panel.fit(
            f"""文档ID: {result.get('document_id', 'N/A')}
文件名: {result.get('filename', 'N/A')}
处理块数: {result.get('chunks_processed', 0)}
集合: {result.get('collection', 'default')}""",
            title="上传结果"
        ))
    
    async def ask_question(self, question: str, collection: str = "default", stream: bool = False):
        """问答命令"""
        if not question:
            self.console.print("[red]❌ 请输入问题[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
        ) as progress:
            task = progress.add_task("正在思考...", total=None)
            result = self.demo.ask_question(question, collection, stream)
            progress.update(task, completed=True)
        
        if "error" in result:
            self.console.print(f"[red]❌ 回答失败: {result['error']}[/red]")
            return
        
        # 显示答案
        answer_panel = Panel(
            result.get('answer', '无答案'),
            title="🤖 答案",
            border_style="green"
        )
        self.console.print(answer_panel)
        
        # 显示元信息
        info_table = Table(show_header=False)
        info_table.add_row("置信度", f"{result.get('confidence', 0):.2f}")
        info_table.add_row("处理时间", f"{result.get('processing_time', 0):.2f}秒")
        
        if 'token_usage' in result:
            usage = result['token_usage']
            info_table.add_row("Token消耗", f"输入:{usage.get('prompt_tokens', 0)}, 输出:{usage.get('completion_tokens', 0)}")
        
        self.console.print(info_table)
        
        # 显示来源
        if result.get('sources'):
            self.console.print("\n[blue]📚 来源文档:[/blue]")
            for i, source in enumerate(result['sources'][:3], 1):
                preview = source.get('content_preview', '')[:100] + "..."
                self.console.print(f"{i}. {preview}")
    
    async def chat_session(self, messages: list, collection: str = "default"):
        """对话命令"""
        if not messages:
            self.console.print("[red]❌ 请提供对话消息[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
        ) as progress:
            task = progress.add_task("处理对话...", total=None)
            result = self.demo.chat_session(messages, collection)
            progress.update(task, completed=True)
        
        if "error" in result:
            self.console.print(f"[red]❌ 对话失败: {result['error']}[/red]")
            return
        
        self.console.print(f"[green]会话ID: {result.get('session_id', 'N/A')}[/green]")
        self.console.print(Panel(result.get('answer', '无回答'), title="💬 回答"))
    
    async def list_collections(self):
        """列出集合命令"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/v1/collections") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        collections = data.get('collections', [])
                        
                        if not collections:
                            self.console.print("[yellow]暂无文档集合[/yellow]")
                            return
                        
                        table = Table(title="文档集合列表")
                        table.add_column("名称", style="cyan")
                        table.add_column("文档数", style="magenta")
                        table.add_column("块数", style="green")
                        table.add_column("创建时间", style="blue")
                        
                        for col in collections:
                            table.add_row(
                                col['name'],
                                str(col['document_count']),
                                str(col['chunk_count']),
                                col['created_at']
                            )
                        
                        self.console.print(table)
                    else:
                        self.console.print(f"[red]❌ 获取集合列表失败: {resp.status}[/red]")
        except Exception as e:
            self.console.print(f"[red]❌ 请求失败: {e}[/red]")
    
    async def search_documents(self, query: str, collection: str = "default", top_k: int = 5):
        """搜索文档命令"""
        if not query:
            self.console.print("[red]❌ 请输入搜索查询[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
        ) as progress:
            task = progress.add_task("搜索文档...", total=None)
            result = self.demo.search_documents(query, collection, top_k)
            progress.update(task, completed=True)
        
        if "error" in result:
            self.console.print(f"[red]❌ 搜索失败: {result['error']}[/red]")
            return
        
        results = result.get('results', [])
        if not results:
            self.console.print("[yellow]未找到相关文档[/yellow]")
            return
        
        self.console.print(f"[green]找到 {len(results)} 个结果:[/green]\n")
        
        for i, doc in enumerate(results, 1):
            self.console.print(Panel(
                doc.get('content', '')[:200] + "...",
                title=f"📄 结果 {i} (相似度: {doc.get('similarity_score', 0):.2f})",
                subtitle=f"文档ID: {doc.get('document_id', 'N/A')}"
            ))


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="KnowledgeHubAI 命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s health                           # 健康检查
  %(prog)s upload document.pdf --collection my_docs    # 上传文档
  %(prog)s ask "什么是机器学习？"           # 问答
  %(prog)s chat --message "你好" --message "介绍一下公司"  # 对话
  %(prog)s collections                      # 列出集合
  %(prog)s search "人工智能"                # 搜索文档
        """
    )
    
    parser.add_argument('--url', default='http://localhost:8000', 
                       help='API服务地址 (默认: http://localhost:8000)')
    parser.add_argument('--api-key', help='API密钥')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 健康检查命令
    subparsers.add_parser('health', help='检查系统健康状态')
    
    # 上传命令
    upload_parser = subparsers.add_parser('upload', help='上传文档')
    upload_parser.add_argument('file', help='文档文件路径')
    upload_parser.add_argument('--collection', default='default', help='集合名称')
    
    # 问答命令
    ask_parser = subparsers.add_parser('ask', help='问答')
    ask_parser.add_argument('question', nargs='?', help='问题')
    ask_parser.add_argument('--collection', default='default', help='集合名称')
    ask_parser.add_argument('--stream', action='store_true', help='启用流式响应')
    
    # 对话命令
    chat_parser = subparsers.add_parser('chat', help='多轮对话')
    chat_parser.add_argument('--message', action='append', help='对话消息')
    chat_parser.add_argument('--collection', default='default', help='集合名称')
    
    # 集合列表命令
    subparsers.add_parser('collections', help='列出所有文档集合')
    
    # 搜索命令
    search_parser = subparsers.add_parser('search', help='搜索文档')
    search_parser.add_argument('query', help='搜索查询')
    search_parser.add_argument('--collection', default='default', help='集合名称')
    search_parser.add_argument('--top-k', type=int, default=5, help='返回结果数量')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 设置API密钥
    if args.api_key:
        import os
        os.environ['API_KEY'] = args.api_key
    
    cli = KnowledgeHubCLI(args.url)
    
    try:
        if args.command == 'health':
            await cli.health_check()
        elif args.command == 'upload':
            await cli.upload_document(args.file, args.collection)
        elif args.command == 'ask':
            if not args.question:
                # 交互式问答模式
                while True:
                    try:
                        question = input("\n❓ 请输入问题 (输入 'quit' 退出): ").strip()
                        if question.lower() in ['quit', 'exit', '退出']:
                            break
                        if question:
                            await cli.ask_question(question, args.collection, args.stream)
                    except KeyboardInterrupt:
                        print("\n再见!")
                        break
            else:
                await cli.ask_question(args.question, args.collection, args.stream)
        elif args.command == 'chat':
            messages = []
            if args.message:
                for msg in args.message:
                    messages.append({"role": "user", "content": msg})
            await cli.chat_session(messages, args.collection)
        elif args.command == 'collections':
            await cli.list_collections()
        elif args.command == 'search':
            await cli.search_documents(args.query, args.collection, args.top_k)
            
    except KeyboardInterrupt:
        print("\n操作被用户中断")
    except Exception as e:
        print(f"❌ 执行出错: {e}")


if __name__ == "__main__":
    asyncio.run(main())