"""FastAPI应用主文件"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
import uvicorn
import logging

from .handlers import router
from ..config.settings import get_settings
from ..config.logging_config import setup_logging
from ..core import get_knowledge_hub_ai

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """创建FastAPI应用"""
    settings = get_settings()
    
    # 创建应用实例
    app = FastAPI(
        title=settings.app.name,
        version=settings.app.version,
        description="企业知识库问答系统API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )
    
    # 添加CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由
    app.include_router(router)
    
    # 异常处理
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "请求参数验证失败",
                    "details": exc.errors()
                }
            }
        )
    
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": exc.detail
                }
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "内部服务器错误"
                }
            }
        )
    
    # 生命周期事件
    @app.on_event("startup")
    async def startup_event():
        """应用启动事件"""
        setup_logging()
        logger.info("Starting KnowledgeHubAI API server...")
        
        # 初始化知识库
        try:
            knowledge_hub = get_knowledge_hub_ai()
            await knowledge_hub.initialize()
            logger.info("KnowledgeHubAI initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize KnowledgeHubAI: {e}")
            raise
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭事件"""
        logger.info("Shutting down KnowledgeHubAI API server...")
        
        # 清理资源
        try:
            knowledge_hub = get_knowledge_hub_ai()
            await knowledge_hub.cleanup()
            logger.info("KnowledgeHubAI cleaned up successfully")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    return app


def run_server():
    """运行服务器"""
    settings = get_settings()
    
    app = create_app()
    
    # 移除workers参数以避免启动问题
    uvicorn.run(
        app,
        host=settings.api.host,
        port=settings.api.port,
        log_level=settings.app.log_level.lower(),
        timeout_keep_alive=settings.api.timeout
    )


# 导出FastAPI应用实例
__all__ = ['app']

if __name__ == "__main__":
    run_server()

# 全局FastAPI应用实例
app = create_app()

