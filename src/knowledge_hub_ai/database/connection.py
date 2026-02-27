"""数据库连接管理"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import logging

from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """数据库基类"""
    pass


# 全局引擎和会话工厂
_async_engine = None
_async_sessionmaker = None


async def get_engine():
    """获取异步数据库引擎"""
    global _async_engine
    
    if _async_engine is None:
        settings = get_settings()
        db_config = settings.database.postgresql
        
        # 构建连接字符串
        conn_str = (
            f"postgresql+asyncpg://{db_config['username']}:{db_config['password']}"
            f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        )
        
        _async_engine = create_async_engine(
            conn_str,
            pool_size=db_config.get('pool_size', 20),
            max_overflow=db_config.get('max_overflow', 10),
            echo=False
        )
        
        logger.info("Database engine created successfully")
    
    return _async_engine


def get_sessionmaker():
    """获取异步会话工厂"""
    global _async_sessionmaker
    
    if _async_sessionmaker is None:
        _async_sessionmaker = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    return _async_sessionmaker


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话的依赖注入函数"""
    async_session = get_sessionmaker()
    async with async_session() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            await session.close()


async def init_database():
    """初始化数据库表结构"""
    try:
        engine = await get_engine()
        async with engine.begin() as conn:
            # 创建所有表
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def close_database():
    """关闭数据库连接"""
    global _async_engine
    
    if _async_engine:
        await _async_engine.dispose()
        _async_engine = None
        logger.info("Database connection closed")


# 数据库模型示例
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from datetime import datetime


class DocumentRecord(Base):
    """文档记录表"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True)
    document_id = Column(String, unique=True, index=True)
    filename = Column(String, nullable=False)
    content_type = Column(String)
    size = Column(Integer)
    collection_name = Column(String, index=True)
    is_faq = Column(String, default='false')
    status = Column(String, default='uploaded')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FAQRecord(Base):
    """FAQ记录表"""
    __tablename__ = 'faq_records'
    
    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String, index=True)
    keywords = Column(JSON)
    collection_name = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)