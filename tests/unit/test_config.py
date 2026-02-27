"""配置管理模块测试"""

import pytest
import os
from unittest.mock import patch, MagicMock

from src.knowledge_hub_ai.config.settings import Settings, get_settings
from src.knowledge_hub_ai.config.logging_config import setup_logging


class TestSettings:
    """配置设置测试"""
    
    def test_settings_initialization(self):
        """测试配置初始化"""
        with patch('src.knowledge_hub_ai.config.settings.Settings._find_config_file') as mock_find:
            mock_find.return_value = 'config/test_config.yaml'
            with patch('builtins.open', MagicMock()):
                with patch('yaml.safe_load', return_value={'app': {'name': 'test'}}):
                    settings = Settings()
                    assert settings.app.name == 'test'
    
    def test_get_config_value(self):
        """测试获取配置值"""
        with patch.object(Settings, '_config_data', {'app': {'name': 'test'}}):
            settings = Settings.__new__(Settings)
            settings._config_data = {'app': {'name': 'test'}}
            assert settings.get('app.name') == 'test'
            assert settings.get('nonexistent.key', 'default') == 'default'
    
    def test_set_config_value(self):
        """测试设置配置值"""
        settings = Settings.__new__(Settings)
        settings._config_data = {}
        settings.set('app.name', 'test')
        assert settings._config_data['app']['name'] == 'test'


class TestLoggingConfig:
    """日志配置测试"""
    
    @patch('src.knowledge_hub_ai.config.logging_config.structlog.configure')
    @patch('logging.config.dictConfig')
    def test_setup_logging(self, mock_dict_config, mock_structlog_configure):
        """测试日志设置"""
        with patch('src.knowledge_hub_ai.config.settings.get_settings') as mock_get_settings:
            mock_settings = MagicMock()
            mock_settings.monitoring.logging = {
                'level': 'INFO',
                'file_path': './logs/test.log',
                'format': 'json',
                'rotation': 'daily',
                'retention_days': 30
            }
            mock_get_settings.return_value = mock_settings
            
            setup_logging()
            
            mock_structlog_configure.assert_called_once()
            mock_dict_config.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])