#!/usr/bin/env python3
"""
Phoenix监控服务启动脚本
用于本地运行Arize Phoenix监控面板
"""

import phoenix as px
import signal
import sys
import time

def signal_handler(sig, frame):
    print('\n🛑 正在关闭Phoenix服务...')
    sys.exit(0)

def main():
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("🚀 启动Phoenix监控服务...")
    print(f"Phoenix版本: {px.__version__}")
    
    try:
        # 启动Phoenix应用
        session = px.launch_app()
        print("✅ Phoenix服务已启动!")
        print("🌍 访问地址: http://localhost:6006/")
        print("📖 文档地址: https://arize.com/docs/phoenix")
        print("💡 按 Ctrl+C 停止服务")
        print("-" * 50)
        
        # 保持服务运行
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 服务被用户中断")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()