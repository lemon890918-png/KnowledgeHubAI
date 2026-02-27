"""日志配置模块"""

import logging
import logging.config
from typing import Dict, Any
import logging
from pathlib import Path

# 导入structlog
try:
    import structlog
except ImportError:
    structlog = None

from .settings import get_settings


def setup_logging() -> None:
    """设置应用程序日志配置"""
    settings = get_settings()
    log_config = settings.monitoring.logging
    
    # 创建日志目录
    log_dir = Path(log_config.get('file_path', './logs')).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 配置structlog
    if structlog is not None:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.stdlib.render_to_log_kwargs,
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    else:
        # 如果没有structlog，使用标准logging
        logging.basicConfig(
            level=getattr(logging, log_config.get('level', 'INFO')),
            format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        )
    
    # 基础logging配置
    logging_config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            },
            'json': {
                '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
                'format': '%(asctime)s %(name)s %(levelname)s %(message)s'
            },
        },
        'handlers': {
            'console': {
                'level': log_config.get('level', 'INFO'),
                'class': 'logging.StreamHandler',
                'formatter': 'standard',
            },
            'file': {
                'level': log_config.get('level', 'INFO'),
                'class': 'logging.handlers.TimedRotatingFileHandler',
                'filename': log_config.get('file_path', './logs/app.log'),
                'when': log_config.get('rotation', 'midnight'),
                'interval': 1,
                'backupCount': log_config.get('retention_days', 30),
                'formatter': log_config.get('format', 'json') == 'json' and 'json' or 'standard',
            },
        },
        'loggers': {
            '': {  # root logger
                'handlers': ['console', 'file'],
                'level': log_config.get('level', 'INFO'),
                'propagate': False,
            },
            'knowledge_hub_ai': {
                'handlers': ['console', 'file'],
                'level': log_config.get('level', 'INFO'),
                'propagate': False,
            },
            'uvicorn': {
                'handlers': ['console', 'file'],
                'level': 'INFO',
                'propagate': False,
            },
            'uvicorn.error': {
                'handlers': ['console', 'file'],
                'level': 'INFO',
                'propagate': False,
            },
            'uvicorn.access': {
                'handlers': ['console', 'file'],
                'level': 'INFO',
                'propagate': False,
            },
        }
    }
    
    logging.config.dictConfig(logging_config)


def get_logger(name: str) -> logging.Logger:
    """获取命名日志记录器"""
    return logging.getLogger(name)


# 预定义的日志记录器
logger = get_logger(__name__)