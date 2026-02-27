"""Agent Skills风格的Prompt管理器 - 支持渐进式加载和动态配置"""

from typing import Dict, Any, List, Optional, Union
import yaml
import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class SkillLoadLevel(Enum):
    """技能加载级别 - 实现渐进式披露"""
    METADATA_ONLY = 1  # 仅元数据（启动时加载）
    FULL_INSTRUCTIONS = 2  # 完整指令（触发时加载）
    RESOURCES_ON_DEMAND = 3  # 资源按需加载（执行时加载）


@dataclass
class SkillMetadata:
    """技能元数据 - Level 1加载内容"""
    name: str
    description: str
    category: str = "general"
    version: str = "1.0.0"
    author: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_modified: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class SkillResource:
    """技能资源引用"""
    type: str  # "file", "script", "api", "template"
    path: str
    description: str = ""
    required: bool = False


@dataclass
class AgentSkill:
    """Agent技能实体 - 对应SKILL.md文件"""
    metadata: SkillMetadata
    instructions: str  # 主要指令内容
    examples: List[str] = field(default_factory=list)
    guidelines: List[str] = field(default_factory=list)
    resources: List[SkillResource] = field(default_factory=list)
    variables: List[str] = field(default_factory=list)
    # 运行时属性
    loaded_level: SkillLoadLevel = SkillLoadLevel.METADATA_ONLY
    last_used: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "metadata": {
                "name": self.metadata.name,
                "description": self.metadata.description,
                "category": self.metadata.category,
                "version": self.metadata.version,
                "author": self.metadata.author,
                "tags": self.metadata.tags,
                "created_at": self.metadata.created_at,
                "last_modified": self.metadata.last_modified
            },
            "instructions": self.instructions,
            "examples": self.examples,
            "guidelines": self.guidelines,
            "resources": [
                {
                    "type": res.type,
                    "path": res.path,
                    "description": res.description,
                    "required": res.required
                } for res in self.resources
            ],
            "variables": self.variables
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentSkill':
        """从字典创建技能实例"""
        metadata_data = data.get("metadata", {})
        metadata = SkillMetadata(
            name=metadata_data.get("name", ""),
            description=metadata_data.get("description", ""),
            category=metadata_data.get("category", "general"),
            version=metadata_data.get("version", "1.0.0"),
            author=metadata_data.get("author", ""),
            tags=metadata_data.get("tags", []),
            created_at=metadata_data.get("created_at", datetime.now().isoformat()),
            last_modified=metadata_data.get("last_modified", datetime.now().isoformat())
        )
        
        resources_data = data.get("resources", [])
        resources = [
            SkillResource(
                type=res.get("type", ""),
                path=res.get("path", ""),
                description=res.get("description", ""),
                required=res.get("required", False)
            ) for res in resources_data
        ]
        
        return cls(
            metadata=metadata,
            instructions=data.get("instructions", ""),
            examples=data.get("examples", []),
            guidelines=data.get("guidelines", []),
            resources=resources,
            variables=data.get("variables", [])
        )


class SkillStorageBackend:
    """技能存储后端抽象基类"""
    
    def load_skill_metadata(self, skill_name: str) -> Optional[SkillMetadata]:
        """加载技能元数据（Level 1）"""
        raise NotImplementedError
    
    def load_full_skill(self, skill_name: str) -> Optional[AgentSkill]:
        """加载完整技能（Level 2）"""
        raise NotImplementedError
    
    def load_resource(self, skill_name: str, resource_path: str) -> Optional[Any]:
        """加载资源（Level 3）"""
        raise NotImplementedError
    
    def save_skill(self, skill: AgentSkill) -> bool:
        """保存技能"""
        raise NotImplementedError
    
    def list_skills(self) -> List[str]:
        """列出所有技能名称"""
        raise NotImplementedError


class FileSystemSkillStorage(SkillStorageBackend):
    """文件系统存储后端"""
    
    def __init__(self, skills_base_path: str = "./skills"):
        self.skills_base_path = Path(skills_base_path)
        self.skills_base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized file system skill storage at {self.skills_base_path}")
    
    def _get_skill_path(self, skill_name: str) -> Path:
        """获取技能目录路径"""
        return self.skills_base_path / skill_name
    
    def _get_skill_md_path(self, skill_name: str) -> Path:
        """获取SKILL.md文件路径"""
        return self._get_skill_path(skill_name) / "SKILL.md"
    
    def load_skill_metadata(self, skill_name: str) -> Optional[SkillMetadata]:
        """加载技能元数据"""
        skill_md_path = self._get_skill_md_path(skill_name)
        if not skill_md_path.exists():
            return None
        
        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析YAML frontmatter
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    yaml_content = parts[1].strip()
                    metadata_dict = yaml.safe_load(yaml_content) or {}
                    
                    return SkillMetadata(
                        name=metadata_dict.get("name", skill_name),
                        description=metadata_dict.get("description", ""),
                        category=metadata_dict.get("category", "general"),
                        version=metadata_dict.get("version", "1.0.0"),
                        author=metadata_dict.get("author", ""),
                        tags=metadata_dict.get("tags", [])
                    )
        except Exception as e:
            logger.error(f"Failed to load metadata for skill {skill_name}: {e}")
        
        return None
    
    def load_full_skill(self, skill_name: str) -> Optional[AgentSkill]:
        """加载完整技能"""
        skill_md_path = self._get_skill_md_path(skill_name)
        if not skill_md_path.exists():
            return None
        
        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析SKILL.md格式
            metadata = None
            instructions = ""
            examples = []
            guidelines = []
            resources = []
            variables = []
            
            # 解析YAML frontmatter
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    yaml_content = parts[1].strip()
                    instructions_content = parts[2].strip()
                    
                    metadata_dict = yaml.safe_load(yaml_content) or {}
                    metadata = SkillMetadata(
                        name=metadata_dict.get("name", skill_name),
                        description=metadata_dict.get("description", ""),
                        category=metadata_dict.get("category", "general"),
                        version=metadata_dict.get("version", "1.0.0"),
                        author=metadata_dict.get("author", ""),
                        tags=metadata_dict.get("tags", [])
                    )
                    
                    # 解析指令内容
                    lines = instructions_content.split('\n')
                    current_section = None
                    
                    for line in lines:
                        line = line.strip()
                        if line.startswith("# "):
                            section_title = line[2:].lower()
                            if "instruction" in section_title:
                                current_section = "instructions"
                                instructions = ""
                            elif "example" in section_title:
                                current_section = "examples"
                            elif "guideline" in section_title:
                                current_section = "guidelines"
                            elif "resource" in section_title:
                                current_section = "resources"
                            elif "variable" in section_title:
                                current_section = "variables"
                        elif line.startswith("- ") and current_section in ["examples", "guidelines"]:
                            item = line[2:].strip()
                            if current_section == "examples":
                                examples.append(item)
                            elif current_section == "guidelines":
                                guidelines.append(item)
                        elif line and current_section == "instructions":
                            instructions += line + "\n"
                        elif line and current_section == "variables":
                            variables.extend([v.strip() for v in line.split(",") if v.strip()])
                
                # 创建技能实例
                if metadata:
                    skill = AgentSkill(
                        metadata=metadata,
                        instructions=instructions.strip(),
                        examples=examples,
                        guidelines=guidelines,
                        resources=resources,
                        variables=variables,
                        loaded_level=SkillLoadLevel.FULL_INSTRUCTIONS
                    )
                    return skill
                    
        except Exception as e:
            logger.error(f"Failed to load full skill {skill_name}: {e}")
        
        return None
    
    def load_resource(self, skill_name: str, resource_path: str) -> Optional[Any]:
        """加载资源文件"""
        try:
            resource_full_path = self._get_skill_path(skill_name) / resource_path
            if resource_full_path.exists():
                if resource_full_path.suffix.lower() in ['.txt', '.md', '.yaml', '.yml']:
                    with open(resource_full_path, 'r', encoding='utf-8') as f:
                        return f.read()
                else:
                    # 二进制文件
                    with open(resource_full_path, 'rb') as f:
                        return f.read()
        except Exception as e:
            logger.error(f"Failed to load resource {resource_path} for skill {skill_name}: {e}")
        return None
    
    def save_skill(self, skill: AgentSkill) -> bool:
        """保存技能到文件系统"""
        try:
            skill_path = self._get_skill_path(skill.metadata.name)
            skill_path.mkdir(parents=True, exist_ok=True)
            
            # 创建SKILL.md内容
            yaml_frontmatter = {
                "name": skill.metadata.name,
                "description": skill.metadata.description,
                "category": skill.metadata.category,
                "version": skill.metadata.version,
                "author": skill.metadata.author,
                "tags": skill.metadata.tags
            }
            
            skill_md_content = "---\n"
            skill_md_content += yaml.dump(yaml_frontmatter, default_flow_style=False, allow_unicode=True)
            skill_md_content += "---\n\n"
            
            if skill.instructions:
                skill_md_content += "# Instructions\n\n"
                skill_md_content += skill.instructions + "\n\n"
            
            if skill.examples:
                skill_md_content += "# Examples\n\n"
                for example in skill.examples:
                    skill_md_content += f"- {example}\n"
                skill_md_content += "\n"
            
            if skill.guidelines:
                skill_md_content += "# Guidelines\n\n"
                for guideline in skill.guidelines:
                    skill_md_content += f"- {guideline}\n"
                skill_md_content += "\n"
            
            if skill.variables:
                skill_md_content += "# Variables\n\n"
                skill_md_content += ", ".join(skill.variables) + "\n\n"
            
            # 写入文件
            skill_md_path = skill_path / "SKILL.md"
            with open(skill_md_path, 'w', encoding='utf-8') as f:
                f.write(skill_md_content)
            
            logger.info(f"Saved skill {skill.metadata.name} to {skill_md_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save skill {skill.metadata.name}: {e}")
            return False
    
    def list_skills(self) -> List[str]:
        """列出所有技能"""
        skills = []
        if self.skills_base_path.exists():
            for item in self.skills_base_path.iterdir():
                if item.is_dir() and (item / "SKILL.md").exists():
                    skills.append(item.name)
        return skills


class DatabaseSkillStorage(SkillStorageBackend):
    """数据库存储后端（示例实现）"""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        # 这里应该初始化数据库连接
        logger.info(f"Initialized database skill storage with {connection_string}")
    
    # 实现各种存储方法...
    def load_skill_metadata(self, skill_name: str) -> Optional[SkillMetadata]:
        # 数据库查询实现
        pass
    
    def load_full_skill(self, skill_name: str) -> Optional[AgentSkill]:
        # 数据库查询实现
        pass
    
    def load_resource(self, skill_name: str, resource_path: str) -> Optional[Any]:
        # 数据库查询实现
        pass
    
    def save_skill(self, skill: AgentSkill) -> bool:
        # 数据库存储实现
        pass
    
    def list_skills(self) -> List[str]:
        # 数据库查询实现
        return []


class AgentSkillsPromptManager:
    """Agent Skills风格的Prompt管理器"""
    
    def __init__(self, storage_backend: SkillStorageBackend = None):
        self.storage_backend = storage_backend or FileSystemSkillStorage()
        self._metadata_cache: Dict[str, SkillMetadata] = {}  # Level 1缓存
        self._full_skills_cache: Dict[str, AgentSkill] = {}  # Level 2缓存
        self._active_skills: Dict[str, AgentSkill] = {}  # 当前激活的技能
        
        # 初始化时加载所有元数据
        self._preload_metadata()
        logger.info(f"AgentSkillsPromptManager initialized with {len(self._metadata_cache)} skills")
    
    def _preload_metadata(self):
        """预加载所有技能元数据（Level 1）"""
        skill_names = self.storage_backend.list_skills()
        for skill_name in skill_names:
            metadata = self.storage_backend.load_skill_metadata(skill_name)
            if metadata:
                self._metadata_cache[skill_name] = metadata
        logger.debug(f"Preloaded metadata for {len(self._metadata_cache)} skills")
    
    def get_available_skills(self) -> List[Dict[str, str]]:
        """获取可用技能列表（仅元数据）"""
        return [
            {
                "name": metadata.name,
                "description": metadata.description,
                "category": metadata.category,
                "tags": metadata.tags
            }
            for metadata in self._metadata_cache.values()
        ]
    
    def find_matching_skills(self, query: str) -> List[str]:
        """根据查询找到匹配的技能"""
        matching_skills = []
        query_lower = query.lower()
        
        for skill_name, metadata in self._metadata_cache.items():
            # 基于描述和标签的简单匹配
            if (query_lower in metadata.description.lower() or 
                query_lower in metadata.name.lower() or
                any(query_lower in tag.lower() for tag in metadata.tags)):
                matching_skills.append(skill_name)
        
        return matching_skills
    
    def activate_skill(self, skill_name: str) -> Optional[AgentSkill]:
        """激活技能（加载完整内容）"""
        # 如果已经在缓存中，直接返回
        if skill_name in self._full_skills_cache:
            skill = self._full_skills_cache[skill_name]
            skill.loaded_level = SkillLoadLevel.FULL_INSTRUCTIONS
            skill.last_used = datetime.now()
            self._active_skills[skill_name] = skill
            logger.debug(f"Activated skill {skill_name} from cache")
            return skill
        
        # 从存储后端加载
        skill = self.storage_backend.load_full_skill(skill_name)
        if skill:
            self._full_skills_cache[skill_name] = skill
            skill.loaded_level = SkillLoadLevel.FULL_INSTRUCTIONS
            skill.last_used = datetime.now()
            self._active_skills[skill_name] = skill
            logger.info(f"Activated skill {skill_name}")
            return skill
        
        logger.warning(f"Failed to activate skill {skill_name}")
        return None
    
    def deactivate_skill(self, skill_name: str) -> bool:
        """停用技能（释放资源）"""
        if skill_name in self._active_skills:
            del self._active_skills[skill_name]
            # 可以选择保留缓存或清除缓存
            logger.info(f"Deactivated skill {skill_name}")
            return True
        return False
    
    def get_active_skills(self) -> List[AgentSkill]:
        """获取当前激活的技能"""
        return list(self._active_skills.values())
    
    def format_prompt_with_skill(self, skill_name: str, **kwargs) -> str:
        """使用指定技能格式化Prompt"""
        skill = self.activate_skill(skill_name)
        if not skill:
            raise ValueError(f"Skill '{skill_name}' not available")
        
        # 验证必需变量
        missing_vars = set(skill.variables) - set(kwargs.keys())
        if missing_vars:
            raise ValueError(f"Missing required variables for skill '{skill_name}': {missing_vars}")
        
        # 格式化指令
        try:
            formatted_instructions = skill.instructions.format(**kwargs)
            
            # 构建完整Prompt
            prompt_parts = []
            
            # 添加技能上下文
            prompt_parts.append(f"[SKILL CONTEXT: {skill.metadata.name}]")
            prompt_parts.append(formatted_instructions)
            
            # 添加指南（如果有）
            if skill.guidelines:
                prompt_parts.append("\n[GUIDELINES]")
                for guideline in skill.guidelines:
                    prompt_parts.append(f"- {guideline}")
            
            # 添加示例（如果有）
            if skill.examples:
                prompt_parts.append("\n[EXAMPLES]")
                for example in skill.examples[:2]:  # 限制示例数量
                    prompt_parts.append(f"- {example}")
            
            return "\n".join(prompt_parts)
            
        except KeyError as e:
            raise ValueError(f"Missing variable in skill '{skill_name}': {e}")
        except Exception as e:
            raise ValueError(f"Error formatting prompt with skill '{skill_name}': {e}")
    
    def create_skill(self, skill: AgentSkill) -> bool:
        """创建新技能"""
        success = self.storage_backend.save_skill(skill)
        if success:
            # 更新缓存
            self._metadata_cache[skill.metadata.name] = skill.metadata
            self._full_skills_cache[skill.metadata.name] = skill
        return success
    
    def reload_skills(self):
        """重新加载所有技能"""
        self._metadata_cache.clear()
        self._full_skills_cache.clear()
        self._active_skills.clear()
        self._preload_metadata()
        logger.info("All skills reloaded")


# 全局实例
_agent_skills_prompt_manager: Optional[AgentSkillsPromptManager] = None


def get_agent_skills_prompt_manager(storage_backend: SkillStorageBackend = None) -> AgentSkillsPromptManager:
    """获取全局Agent Skills Prompt管理器实例"""
    global _agent_skills_prompt_manager
    if _agent_skills_prompt_manager is None:
        _agent_skills_prompt_manager = AgentSkillsPromptManager(storage_backend)
    return _agent_skills_prompt_manager


def initialize_agent_skills_manager(config: Dict[str, Any] = None) -> AgentSkillsPromptManager:
    """初始化Agent Skills管理器"""
    config = config or {}
    storage_type = config.get("storage_type", "filesystem")
    
    if storage_type == "filesystem":
        skills_path = config.get("skills_path", "./skills")
        storage_backend = FileSystemSkillStorage(skills_path)
    elif storage_type == "database":
        connection_string = config.get("connection_string", "")
        storage_backend = DatabaseSkillStorage(connection_string)
    else:
        storage_backend = FileSystemSkillStorage()
    
    return get_agent_skills_prompt_manager(storage_backend)