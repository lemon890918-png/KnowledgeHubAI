"""Prompt模板管理器"""

from typing import Dict, Any, List, Optional
import yaml
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class PromptTemplate:
    """Prompt模板类"""
    
    def __init__(self, name: str, template: str, variables: List[str] = None, 
                 description: str = "", metadata: Dict[str, Any] = None):
        self.name = name
        self.template = template
        self.variables = variables or []
        self.description = description
        self.metadata = metadata or {}
    
    def format(self, **kwargs) -> str:
        """格式化模板"""
        try:
            return self.template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing required variable: {e}")
        except Exception as e:
            raise ValueError(f"Error formatting template: {e}")
    
    def validate_variables(self, variables: Dict[str, Any]) -> bool:
        """验证必需变量"""
        missing_vars = set(self.variables) - set(variables.keys())
        if missing_vars:
            logger.warning(f"Missing variables for template {self.name}: {missing_vars}")
            return False
        return True


class PromptManager:
    """Prompt管理器 - 支持动态加载和管理prompt模板"""
    
    def __init__(self, templates_dir: Optional[str] = None):
        self.templates: Dict[str, PromptTemplate] = {}
        self.templates_dir = templates_dir or "./config/prompts"
        self._load_default_templates()
        self._load_from_directory()
    
    def _load_default_templates(self):
        """加载默认模板 - 已移除硬编码模板，使用skill-based动态加载"""
        # 不再加载硬编码的默认模板
        # 所有prompt将通过skill manager动态加载
        logger.info("Default templates loading skipped - using skill-based dynamic loading")
    
    def _load_from_directory(self):
        """从目录加载模板文件"""
        templates_path = Path(self.templates_dir)
        
        if not templates_path.exists():
            logger.info(f"Templates directory not found: {self.templates_dir}")
            return
        
        # 加载YAML文件
        for yaml_file in templates_path.glob("*.yaml"):
            try:
                self._load_yaml_file(yaml_file)
            except Exception as e:
                logger.warning(f"Failed to load template file {yaml_file}: {e}")
        
        # 加载YML文件
        for yml_file in templates_path.glob("*.yml"):
            try:
                self._load_yaml_file(yml_file)
            except Exception as e:
                logger.warning(f"Failed to load template file {yml_file}: {e}")
    
    def _load_yaml_file(self, file_path: Path):
        """加载YAML模板文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        if not isinstance(data, dict):
            raise ValueError(f"Invalid YAML format in {file_path}")
        
        for template_name, template_data in data.items():
            if not isinstance(template_data, dict):
                continue
            
            template = PromptTemplate(
                name=template_name,
                template=template_data.get('template', ''),
                variables=template_data.get('variables', []),
                description=template_data.get('description', ''),
                metadata=template_data.get('metadata', {})
            )
            
            self.templates[template_name] = template
            logger.debug(f"Loaded template: {template_name}")
    
    def get_template(self, name: str) -> Optional[PromptTemplate]:
        """获取模板"""
        return self.templates.get(name)
    
    def add_template(self, template: PromptTemplate):
        """添加模板"""
        self.templates[template.name] = template
        logger.info(f"Added template: {template.name}")
    
    def remove_template(self, name: str) -> bool:
        """移除模板"""
        if name in self.templates:
            del self.templates[name]
            logger.info(f"Removed template: {name}")
            return True
        return False
    
    def list_templates(self) -> List[str]:
        """列出所有模板名称"""
        return list(self.templates.keys())
    
    def get_template_info(self, name: str) -> Optional[Dict[str, Any]]:
        """获取模板信息"""
        template = self.get_template(name)
        if not template:
            return None
        
        return {
            "name": template.name,
            "description": template.description,
            "variables": template.variables,
            "metadata": template.metadata
        }
    
    def format_prompt(self, template_name: str, **kwargs) -> str:
        """格式化prompt"""
        template = self.get_template(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")
        
        if not template.validate_variables(kwargs):
            raise ValueError(f"Invalid variables for template '{template_name}'")
        
        return template.format(**kwargs)
    
    def reload_templates(self):
        """重新加载所有模板"""
        self.templates.clear()
        self._load_default_templates()
        self._load_from_directory()
        logger.info("All templates reloaded")


# 全局实例
prompt_manager = PromptManager()


def get_prompt_manager() -> PromptManager:
    """获取全局Prompt管理器实例"""
    return prompt_manager