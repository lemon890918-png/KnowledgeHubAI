"""测试配置和工具"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

# 环境变量设置
os.environ["TESTING"] = "true"
os.environ["LOG_LEVEL"] = "WARNING"  # 减少测试日志输出