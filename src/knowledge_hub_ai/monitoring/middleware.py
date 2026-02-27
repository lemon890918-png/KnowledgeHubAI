"""监控中间件"""

from typing import Callable, Awaitable
from fastapi import Request, Response
import time
import logging

from .metrics import get_metrics_collector

logger = logging.getLogger(__name__)


class MonitoringMiddleware:
    """监控中间件"""
    
    def __init__(self, app):
        self.app = app
        self.metrics = get_metrics_collector()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # 包装send方法以捕获响应
        async def wrapped_send(message):
            if message["type"] == "http.response.start":
                # 记录响应状态码
                status_code = message["status"]
                self.metrics.record_request(
                    endpoint=request.url.path,
                    method=request.method,
                    status=status_code,
                    duration=time.time() - start_time
                )
                
                # 记录活跃连接
                self.metrics.decrement_connections()
            
            await send(message)
        
        # 创建请求对象
        request = Request(scope, receive)
        
        # 记录开始时间
        start_time = time.time()
        
        # 记录活跃连接
        self.metrics.increment_connections()
        
        try:
            await self.app(scope, receive, wrapped_send)
        except Exception as e:
            # 记录错误
            self.metrics.record_error(
                error_type=type(e).__name__,
                component="middleware"
            )
            raise


def add_monitoring_middleware(app):
    """为应用添加监控中间件"""
    app.add_middleware(MonitoringMiddleware)