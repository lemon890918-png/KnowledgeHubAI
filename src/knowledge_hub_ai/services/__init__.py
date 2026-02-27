"""服务模块初始化"""

from .elasticsearch_service import ElasticsearchService, get_es_service

__all__ = [
    "ElasticsearchService",
    "get_es_service"
]