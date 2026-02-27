"""配置管理模块 - 统一的配置加载和管理"""

import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
from dataclasses import dataclass, field
import yaml
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()


@dataclass
class AppConfig:
    """应用配置"""
    name: str = "KnowledgeHubAI"
    version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    timezone: str = "Asia/Shanghai"


@dataclass
class APISettings:
    """API配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    timeout: int = 300
    max_upload_size: str = "50MB"
    cors_origins: list = field(default_factory=lambda: ["http://localhost:3000"])


@dataclass
class DatabaseConfig:
    """数据库配置"""
    postgresql: Dict[str, Any] = field(default_factory=dict)
    elasticsearch: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorStoreConfig:
    """向量存储配置"""
    provider: str = "chroma"
    pgvector: Dict[str, Any] = field(default_factory=dict)
    chroma: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelProviders:
    """模型提供者配置"""
    llm: Dict[str, Any] = field(default_factory=dict)
    embedding: Dict[str, Any] = field(default_factory=dict)
    rerank: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentProcessingConfig:
    """文档处理配置"""
    chunk_size: int = 512
    chunk_overlap: int = 50
    separators: list = field(default_factory=lambda: ["\n\n", "\n", " ", ""])
    supported_formats: list = field(default_factory=lambda: [".pdf", ".docx", ".pptx", ".xlsx", ".txt", ".md"])
    pdf: Dict[str, Any] = field(default_factory=dict)
    word: Dict[str, Any] = field(default_factory=dict)
    excel: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QAPipelineConfig:
    """问答流程配置"""
    question_classifier: Dict[str, Any] = field(default_factory=dict)
    retrieval: Dict[str, Any] = field(default_factory=dict)
    relevance_filter: Dict[str, Any] = field(default_factory=dict)
    answer_generation: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MonitoringConfig:
    """监控配置"""
    phoenix: Dict[str, Any] = field(default_factory=dict)
    prometheus: Dict[str, Any] = field(default_factory=dict)
    logging: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StorageConfig:
    """存储配置"""
    uploads: str = "./data/uploads"
    vectors: str = "./data/vectors"
    documents: str = "./data/documents"
    temp: str = "./data/temp"
    logs: str = "./logs"
    models: str = "./models"


class Settings:
    """全局配置管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._find_config_file()
        self._config_data: Dict[str, Any] = {}
        self._load_config()
        self._validate_config()
        
    def _find_config_file(self) -> str:
        """查找配置文件"""
        possible_paths = [
            Path("./config/config.yaml"),
            Path("./config.yml"),
            Path("../config/config.yaml"),
            Path("../../config/config.yaml")
        ]
        
        for path in possible_paths:
            if path.exists():
                return str(path.absolute())
                
        raise FileNotFoundError("Configuration file not found")
    
    def _load_config(self) -> None:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config_data = yaml.safe_load(f)
            
            # 解析环境变量占位符
            self._config_data = self._resolve_env_vars(self._config_data)
            logger.info(f"Configuration loaded from {self.config_path}")
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def _resolve_env_vars(self, config: Any) -> Any:
        """解析配置中的环境变量占位符"""
        if isinstance(config, dict):
            return {k: self._resolve_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._resolve_env_vars(item) for item in config]
        elif isinstance(config, str) and config.startswith("${") and config.endswith("}"):
            # 处理 ${VAR:-default} 格式
            env_content = config[2:-1]
            if ":-" in env_content:
                var_name, default_value = env_content.split(":-", 1)
                return os.getenv(var_name.strip(), default_value.strip())
            else:
                # 处理 ${VAR} 格式
                return os.getenv(env_content, config)
        else:
            return config
    
    def _validate_config(self) -> None:
        """验证配置完整性"""
        required_sections = ['app', 'api', 'models']
        for section in required_sections:
            if section not in self._config_data:
                raise ValueError(f"Missing required configuration section: {section}")
    
    @property
    def app(self) -> AppConfig:
        """获取应用配置"""
        app_config = self._config_data.get('app', {})
        return AppConfig(**app_config)
    
    @property
    def api(self) -> APISettings:
        """获取API配置"""
        api_config = self._config_data.get('api', {})
        return APISettings(**api_config)
    
    @property
    def database(self) -> DatabaseConfig:
        """获取数据库配置"""
        db_config = self._config_data.get('database', {})
        return DatabaseConfig(**db_config)
    
    @property
    def vector_store(self) -> VectorStoreConfig:
        """获取向量存储配置"""
        vs_config = self._config_data.get('vector_store', {})
        return VectorStoreConfig(**vs_config)
    
    @property
    def models(self) -> ModelProviders:
        """获取模型配置"""
        model_config = self._config_data.get('models', {})
        return ModelProviders(**model_config)
    
    @property
    def document_processing(self) -> DocumentProcessingConfig:
        """获取文档处理配置"""
        doc_config = self._config_data.get('document_processing', {})
        return DocumentProcessingConfig(**doc_config)
    
    @property
    def qa_pipeline(self) -> QAPipelineConfig:
        """获取问答流程配置"""
        pipeline_config = self._config_data.get('qa_pipeline', {})
        return QAPipelineConfig(**pipeline_config)
    
    @property
    def monitoring(self) -> MonitoringConfig:
        """获取监控配置"""
        monitor_config = self._config_data.get('monitoring', {})
        return MonitoringConfig(**monitor_config)
    
    @property
    def storage(self) -> StorageConfig:
        """获取存储配置"""
        storage_config = self._config_data.get('storage', {})
        return StorageConfig(**storage_config)
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """通过路径获取配置值
        
        Args:
            key_path: 配置键路径，如 'models.llm.provider'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self._config_data
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any) -> None:
        """设置配置值
        
        Args:
            key_path: 配置键路径
            value: 要设置的值
        """
        keys = key_path.split('.')
        config = self._config_data
        
        # 导航到倒数第二层
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        # 设置最后一层的值
        config[keys[-1]] = value
    
    def reload(self) -> None:
        """重新加载配置"""
        self._load_config()
        self._validate_config()
        logger.info("Configuration reloaded")


# 全局配置实例
settings = Settings()

# 便捷访问函数
def get_settings() -> Settings:
    """获取全局配置实例"""
    return settings


def get_config_value(key_path: str, default: Any = None) -> Any:
    """便捷函数：通过路径获取配置值"""
    return settings.get(key_path, default)


def set_config_value(key_path: str, value: Any) -> None:
    """便捷函数：设置配置值"""
    settings.set(key_path, value)