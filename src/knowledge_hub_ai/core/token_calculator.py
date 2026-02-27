"""Token统计和成本计算器"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """Token使用统计"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __add__(self, other: 'TokenUsage') -> 'TokenUsage':
        """合并Token使用统计"""
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class CostInfo:
    """成本信息"""
    model_name: str
    provider: str
    input_cost: float = 0.0  # 输入token成本
    output_cost: float = 0.0  # 输出token成本
    total_cost: float = 0.0   # 总成本
    currency: str = "USD"
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "model_name": self.model_name,
            "provider": self.provider,
            "input_cost": self.input_cost,
            "output_cost": self.output_cost,
            "total_cost": self.total_cost,
            "currency": self.currency,
            "timestamp": self.timestamp.isoformat()
        }


class TokenCostCalculator:
    """Token统计和成本计算器"""
    
    # 不同模型的价格表（每1000 tokens的价格）
    MODEL_PRICING = {
        # Qwen模型价格（示例价格，实际需要根据阿里云定价调整）
        "qwen-plus": {
            "input_price": 0.002,   # 每1000输入tokens
            "output_price": 0.006   # 每1000输出tokens
        },
        "qwen-max": {
            "input_price": 0.020,
            "output_price": 0.060
        },
        "qwen-turbo": {
            "input_price": 0.0008,
            "output_price": 0.0024
        },
        
        # OpenAI模型价格
        "gpt-3.5-turbo": {
            "input_price": 0.0015,
            "output_price": 0.0020
        },
        "gpt-4": {
            "input_price": 0.030,
            "output_price": 0.060
        },
        "gpt-4-turbo": {
            "input_price": 0.010,
            "output_price": 0.030
        },
        
        # Embedding模型价格
        "text-embedding-ada-002": {
            "input_price": 0.0001,
            "output_price": 0.0
        },
        
        # 默认价格
        "default": {
            "input_price": 0.001,
            "output_price": 0.003
        }
    }
    
    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path or "./data/costs")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.daily_stats: Dict[str, TokenUsage] = {}
        self._load_daily_stats()
    
    def calculate_cost(self, 
                      model_name: str,
                      prompt_tokens: int,
                      completion_tokens: int,
                      provider: str = "unknown") -> CostInfo:
        """计算成本"""
        try:
            # 获取模型定价
            pricing = self.MODEL_PRICING.get(model_name, self.MODEL_PRICING["default"])
            
            # 计算成本
            input_cost = (prompt_tokens / 1000) * pricing["input_price"]
            output_cost = (completion_tokens / 1000) * pricing["output_price"]
            total_cost = input_cost + output_cost
            
            cost_info = CostInfo(
                model_name=model_name,
                provider=provider,
                input_cost=round(input_cost, 6),
                output_cost=round(output_cost, 6),
                total_cost=round(total_cost, 6)
            )
            
            # 记录到每日统计
            self._record_daily_usage(prompt_tokens, completion_tokens)
            
            logger.debug(f"Cost calculated for {model_name}: ${total_cost:.6f}")
            return cost_info
            
        except Exception as e:
            logger.error(f"Error calculating cost: {e}")
            return CostInfo(model_name=model_name, provider=provider)
    
    def get_token_usage_stats(self, days: int = 7) -> Dict[str, Any]:
        """获取Token使用统计"""
        try:
            today = datetime.utcnow().date()
            stats = {
                "period_days": days,
                "daily_usage": {},
                "totals": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
            
            # 统计指定天数的数据
            for i in range(days):
                date_key = (today - timedelta(days=i)).isoformat()
                if date_key in self.daily_stats:
                    usage = self.daily_stats[date_key]
                    stats["daily_usage"][date_key] = usage.to_dict()
                    stats["totals"]["prompt_tokens"] += usage.prompt_tokens
                    stats["totals"]["completion_tokens"] += usage.completion_tokens
                    stats["totals"]["total_tokens"] += usage.total_tokens
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting token usage stats: {e}")
            return {"error": str(e)}
    
    def get_cost_summary(self, days: int = 7) -> Dict[str, Any]:
        """获取成本汇总"""
        try:
            usage_stats = self.get_token_usage_stats(days)
            if "error" in usage_stats:
                return usage_stats
            
            # 计算总成本（使用平均价格估算）
            total_tokens = usage_stats["totals"]["total_tokens"]
            avg_input_price = sum(pricing["input_price"] for pricing in self.MODEL_PRICING.values()) / len(self.MODEL_PRICING)
            avg_output_price = sum(pricing["output_price"] for pricing in self.MODEL_PRICING.values()) / len(self.MODEL_PRICING)
            
            estimated_cost = (total_tokens / 1000) * ((avg_input_price + avg_output_price) / 2)
            
            return {
                "period_days": days,
                "total_tokens": total_tokens,
                "estimated_cost": round(estimated_cost, 6),
                "currency": "USD",
                "usage_stats": usage_stats
            }
            
        except Exception as e:
            logger.error(f"Error getting cost summary: {e}")
            return {"error": str(e)}
    
    def _record_daily_usage(self, prompt_tokens: int, completion_tokens: int):
        """记录每日使用量"""
        try:
            today_key = datetime.utcnow().date().isoformat()
            
            if today_key not in self.daily_stats:
                self.daily_stats[today_key] = TokenUsage()
            
            self.daily_stats[today_key].prompt_tokens += prompt_tokens
            self.daily_stats[today_key].completion_tokens += completion_tokens
            self.daily_stats[today_key].total_tokens += (prompt_tokens + completion_tokens)
            
            # 保存统计信息
            self._save_daily_stats()
            
        except Exception as e:
            logger.error(f"Error recording daily usage: {e}")
    
    def _save_daily_stats(self):
        """保存每日统计"""
        try:
            file_path = self.storage_path / "daily_stats.json"
            
            stats_data = {
                date_key: usage.to_dict()
                for date_key, usage in self.daily_stats.items()
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(stats_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save daily stats: {e}")
    
    def _load_daily_stats(self):
        """加载每日统计"""
        try:
            file_path = self.storage_path / "daily_stats.json"
            if not file_path.exists():
                return
            
            with open(file_path, 'r', encoding='utf-8') as f:
                stats_data = json.load(f)
            
            for date_key, usage_data in stats_data.items():
                self.daily_stats[date_key] = TokenUsage(
                    prompt_tokens=usage_data["prompt_tokens"],
                    completion_tokens=usage_data["completion_tokens"],
                    total_tokens=usage_data["total_tokens"],
                    timestamp=datetime.fromisoformat(usage_data["timestamp"])
                )
            
            logger.info(f"Loaded token usage stats for {len(self.daily_stats)} days")
            
        except Exception as e:
            logger.error(f"Failed to load daily stats: {e}")

# 全局实例
token_calculator = TokenCostCalculator()


def get_token_calculator() -> TokenCostCalculator:
    """获取全局Token计算器实例"""
    return token_calculator