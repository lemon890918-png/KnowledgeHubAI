#!/usr/bin/env python3
"""
KnowledgeHubAI 使用示例脚本
展示系统的主要功能和使用方法
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Dict, Any

import requests
from src.knowledge_hub_ai.config.settings import get_settings
from src.knowledge_hub_ai.providers.llm_manager import get_llm_manager
from src.knowledge_hub_ai.providers.embedding_manager import get_embedding_manager
from src.knowledge_hub_ai.core.engine import KnowledgeHubEngine


class KnowledgeHubDemo:
    """KnowledgeHubAI演示类"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.api_key = os.getenv("API_KEY", "test-key")
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            response = requests.get(f"{self.base_url}/api/v1/health")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def upload_document(self, file_path: str, collection: str = "demo") -> Dict[str, Any]:
        """上传文档示例"""
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {'collection': collection}
                response = requests.post(
                    f"{self.base_url}/api/v1/upload",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files=files,
                    data=data
                )
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def ask_question(self, question: str, collection: str = "demo", stream: bool = False) -> Dict[str, Any]:
        """问答示例"""
        try:
            payload = {
                "question": question,
                "collection": collection,
                "stream": stream
            }
            response = requests.post(
                f"{self.base_url}/api/v1/ask",
                headers=self.headers,
                json=payload
            )
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def chat_session(self, messages: list, collection: str = "demo") -> Dict[str, Any]:
        """多轮对话示例"""
        try:
            payload = {
                "messages": messages,
                "collection": collection
            }
            response = requests.post(
                f"{self.base_url}/api/v1/chat",
                headers=self.headers,
                json=payload
            )
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def search_documents(self, query: str, collection: str = "demo", top_k: int = 5) -> Dict[str, Any]:
        """文档搜索示例"""
        try:
            payload = {
                "query": query,
                "collection": collection,
                "top_k": top_k
            }
            response = requests.post(
                f"{self.base_url}/api/v1/search",
                headers=self.headers,
                json=payload
            )
            return response.json()
        except Exception as e:
            return {"error": str(e)}


async def demo_basic_qa():
    """基础问答演示"""
    print("=== 基础问答演示 ===")
    
    demo = KnowledgeHubDemo()
    
    # 健康检查
    print("1. 系统健康检查:")
    health = demo.health_check()
    print(json.dumps(health, indent=2, ensure_ascii=False))
    
    # 上传示例文档
    print("\n2. 上传示例文档:")
    # 创建临时测试文档
    test_doc_path = "./temp_test_doc.txt"
    with open(test_doc_path, 'w', encoding='utf-8') as f:
        f.write("""
        公司规章制度
        
        第一条 员工考勤制度
        工作时间：周一至周五，上午9:00-12:00，下午13:30-18:00
        迟到超过30分钟视为旷工半天
        
        第二条 年假制度
        工作满一年的员工享有15天带薪年假
        年假需提前一周申请，经部门经理批准
        
        第三条 加班补偿
        工作日加班按1.5倍工资计算
        周末加班按2倍工资计算
        法定节假日加班按3倍工资计算
        """)
    
    upload_result = demo.upload_document(test_doc_path, "company_rules")
    print(json.dumps(upload_result, indent=2, ensure_ascii=False))
    
    # 等待文档处理完成
    await asyncio.sleep(2)
    
    # 基础问答
    print("\n3. 基础问答:")
    questions = [
        "公司的上班时间是什么时候？",
        "年假有多少天？",
        "加班怎么计算工资？"
    ]
    
    for question in questions:
        print(f"\n问题: {question}")
        result = demo.ask_question(question, "company_rules")
        if "error" not in result:
            print(f"答案: {result.get('answer', '无答案')}")
            print(f"置信度: {result.get('confidence', 0):.2f}")
        else:
            print(f"错误: {result['error']}")
    
    # 清理临时文件
    if os.path.exists(test_doc_path):
        os.remove(test_doc_path)


async def demo_advanced_features():
    """高级功能演示"""
    print("\n=== 高级功能演示 ===")
    
    demo = KnowledgeHubDemo()
    
    # 多轮对话
    print("1. 多轮对话:")
    conversation = [
        {"role": "user", "content": "你好，我想了解一下公司的规章制度"},
        {"role": "assistant", "content": "您好！我可以为您介绍公司的各项规章制度。请问您想了解哪个方面？"},
        {"role": "user", "content": "我想知道考勤方面的规定"}
    ]
    
    chat_result = demo.chat_session(conversation, "company_rules")
    print(json.dumps(chat_result, indent=2, ensure_ascii=False))
    
    # 语义搜索
    print("\n2. 语义搜索:")
    search_result = demo.search_documents("员工福利待遇", "company_rules", 3)
    print(json.dumps(search_result, indent=2, ensure_ascii=False))
    
    # 流式响应
    print("\n3. 流式问答:")
    stream_result = demo.ask_question("请详细介绍一下公司的年假制度", "company_rules", stream=True)
    print("流式响应已启用，实际使用时会逐字返回结果")


async def demo_model_switching():
    """模型切换演示"""
    print("\n=== 模型切换演示 ===")
    
    try:
        # 简单问题使用轻量模型
        simple_questions = [
            "今天星期几？",
            "1+1等于多少？",
            "北京是中国的首都吗？"
        ]
        
        # 复杂问题使用重量模型
        complex_questions = [
            "请分析公司当前的人力资源管理制度存在的问题并提出改进建议",
            "结合行业发展趋势，预测未来三年人工智能对就业市场的影响",
            "详细解释量子计算的基本原理及其在密码学中的应用前景"
        ]
        
        demo = KnowledgeHubDemo()
        
        print("简单问题处理:")
        for question in simple_questions[:2]:  # 只测试前两个
            result = demo.ask_question(question, "general")
            print(f"问题: {question}")
            print(f"答案: {result.get('answer', '无答案')[:100]}...")
            print("---")
        
        print("\n复杂问题处理:")
        for question in complex_questions[:1]:  # 只测试第一个
            result = demo.ask_question(question, "general")
            print(f"问题: {question}")
            print(f"答案: {result.get('answer', '无答案')[:100]}...")
            print("---")
            
    except Exception as e:
        print(f"模型切换演示出错: {e}")


async def demo_error_handling():
    """错误处理演示"""
    print("\n=== 错误处理演示 ===")
    
    demo = KnowledgeHubDemo()
    
    # 测试各种错误情况
    error_cases = [
        ("空问题", ""),
        ("超长问题", "A" * 10000),  # 超长问题
        ("不存在的集合", "测试问题", "nonexistent_collection"),
        ("恶意输入", "<script>alert('xss')</script>")
    ]
    
    for case_name, question, *extra_args in error_cases:
        collection = extra_args[0] if extra_args else "demo"
        print(f"\n测试 {case_name}:")
        try:
            result = demo.ask_question(question, collection)
            if "error" in result:
                print(f"✓ 正确捕获错误: {result['error']}")
            else:
                print("⚠ 未检测到预期错误")
        except Exception as e:
            print(f"✗ 发生异常: {e}")


async def demo_performance_testing():
    """性能测试演示"""
    print("\n=== 性能测试演示 ===")
    
    import time
    
    demo = KnowledgeHubDemo()
    
    # 并发测试
    questions = [
        "什么是机器学习？",
        "Python的优点是什么？",
        "数据库索引的作用？",
        "HTTP和HTTPS的区别？",
        "什么是RESTful API？"
    ]
    
    print("并发问答测试:")
    start_time = time.time()
    
    tasks = []
    for i, question in enumerate(questions):
        task = asyncio.create_task(asyncio.to_thread(
            demo.ask_question, question, "tech_faq"
        ))
        tasks.append(task)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    end_time = time.time()
    
    successful = sum(1 for r in results if not isinstance(r, Exception) and "error" not in r)
    print(f"总请求数: {len(questions)}")
    print(f"成功响应: {successful}")
    print(f"总耗时: {end_time - start_time:.2f}秒")
    print(f"平均响应时间: {(end_time - start_time) / len(questions):.2f}秒")


def create_sample_documents():
    """创建示例文档"""
    print("\n=== 创建示例文档 ===")
    
    sample_docs = {
        "tech_faq.txt": """
        技术常见问题解答
        
        Q: 什么是机器学习？
        A: 机器学习是人工智能的一个分支，通过算法让计算机从数据中学习规律，
           无需明确编程就能做出预测或决策。
        
        Q: Python的主要优势是什么？
        A: Python语法简洁易读，拥有丰富的第三方库生态系统，
           支持多种编程范式，在数据科学和Web开发领域应用广泛。
        
        Q: 数据库索引的作用？
        A: 索引类似于书籍的目录，能够显著提高数据查询速度，
           但会增加插入和更新操作的开销。
        """,
        
        "business_guide.txt": """
        商务沟通指南
        
        邮件写作规范：
        1. 主题明确简洁
        2. 称呼礼貌得体
        3. 内容条理清晰
        4. 结尾表达感谢
        
        会议礼仪：
        1. 准时参加
        2. 提前准备材料
        3. 积极参与讨论
        4. 尊重他人观点
        """
    }
    
    # 创建示例文档目录
    docs_dir = Path("./sample_documents")
    docs_dir.mkdir(exist_ok=True)
    
    # 写入示例文档
    for filename, content in sample_docs.items():
        file_path = docs_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content.strip())
        print(f"创建示例文档: {file_path}")
    
    return str(docs_dir)


async def main():
    """主演示函数"""
    print("🎓 KnowledgeHubAI 系统演示")
    print("=" * 50)
    
    try:
        # 创建示例文档
        docs_dir = create_sample_documents()
        
        # 运行各项演示
        await demo_basic_qa()
        await demo_advanced_features()
        await demo_model_switching()
        await demo_error_handling()
        await demo_performance_testing()
        
        print("\n🎉 演示完成！")
        print("\n💡 提示:")
        print("- 使用 'python examples/demo.py' 运行此演示")
        print("- 确保服务已在 http://localhost:8000 启动")
        print("- 配置正确的API密钥")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  演示被用户中断")
    except Exception as e:
        print(f"\n❌ 演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())