# Agent Skills Prompt Manager

基于Agent Skills设计理念的现代化Prompt管理器，支持渐进式加载、动态配置和可共享的技能管理。

## 🎯 核心设计理念

### 渐进式披露机制 (Progressive Disclosure)
```
Level 1: 元数据加载 (启动时)
├── 仅加载技能名称和描述
├── 占用极少量Token (约100 tokens)
└── 让Agent知道"我能做什么"

Level 2: 指令加载 (触发时)  
├── 加载完整技能指令 (<5000 tokens)
├── 按需进入Context Window
└── 提供具体执行指导

Level 3: 资源加载 (执行时)
├── 按需加载外部资源文件
├── 动态读取参考文档、脚本等
└── 最大化资源利用效率
```

### 标准化SKILL.md格式
```markdown
---
name: skill-name
description: 技能描述
category: 分类
version: 1.0.0
author: 作者
tags: [标签1, 标签2]
---

# Instructions
技能的主要指令内容...

# Examples  
- 使用示例1
- 使用示例2

# Guidelines
- 指导原则1
- 指导原则2

# Variables
variable1, variable2
```

## 🚀 主要特性

### ✅ 动态加载管理
- **按需激活**: 只在需要时加载完整技能
- **智能缓存**: 自动管理技能缓存和生命周期
- **实时发现**: 支持技能的动态发现和匹配

### ✅ 多存储后端支持
- **文件系统**: 默认的本地文件存储
- **数据库**: 支持关系型数据库存储
- **可扩展**: 易于添加新的存储后端

### ✅ 配置驱动
- **环境感知**: 根据环境自动选择存储方式
- **灵活配置**: 支持多种配置选项
- **无缝切换**: 运行时可切换存储后端

## 📁 目录结构

```
skills/
├── qa-basic/
│   └── SKILL.md          # 基础问答技能
├── document-classifier/
│   └── SKILL.md          # 文档分类技能  
├── summary-generator/
│   └── SKILL.md          # 摘要生成技能
└── {custom-skill}/
    └── SKILL.md          # 自定义技能
```

## 💡 使用示例

### 基本使用
```python
from src.knowledge_hub_ai.core.agent_skills_prompt_manager import (
    initialize_agent_skills_manager
)

# 初始化管理器
manager = initialize_agent_skills_manager({
    "storage_type": "filesystem",
    "skills_path": "./skills"
})

# 查看可用技能
skills = manager.get_available_skills()
print(f"可用技能: {[s['name'] for s in skills]}")

# 激活并使用技能
prompt = manager.format_prompt_with_skill(
    "qa-basic",
    context="Python是一种编程语言...",
    question="Python有什么特点？"
)
```

### 技能发现和匹配
```python
# 根据查询找到匹配的技能
matching_skills = manager.find_matching_skills("问答")
print(f"匹配的技能: {matching_skills}")

# 激活特定技能
skill = manager.activate_skill("document-classifier")
```

### 创建新技能
```python
from src.knowledge_hub_ai.core.agent_skills_prompt_manager import (
    AgentSkill, SkillMetadata
)

new_skill = AgentSkill(
    metadata=SkillMetadata(
        name="code-review",
        description="代码审查技能",
        category="development",
        tags=["code", "review"]
    ),
    instructions="你是一个代码审查专家...",
    examples=["审查Python代码", "分析安全性问题"],
    variables=["code", "language"]
)

manager.create_skill(new_skill)
```

## 🔧 配置选项

### 文件系统存储 (默认)
```python
config = {
    "storage_type": "filesystem",
    "skills_path": "./skills"  # 技能文件目录
}
```

### 数据库存储
```python
config = {
    "storage_type": "database", 
    "connection_string": "postgresql://user:pass@localhost/db"
}
```

## 🔄 迁移指南

### 从旧PromptManager迁移
1. **创建skills目录结构**
```bash
mkdir -p skills/{skill-name}
touch skills/{skill-name}/SKILL.md
```

2. **转换Prompt模板**
将原有的硬编码Prompt移动到SKILL.md文件中

3. **更新调用方式**
```python
# 旧方式
prompt = prompt_manager.format_prompt('qa_basic', context=ctx, question=q)

# 新方式  
prompt = agent_skills_manager.format_prompt_with_skill('qa-basic', context=ctx, question=q)
```

## 📊 性能优势

- **启动速度快**: 仅加载轻量级元数据
- **内存占用低**: 智能缓存和资源管理
- **Token效率高**: 按需加载，避免上下文污染
- **扩展性好**: 支持数百个技能同时管理

## 🛠️ 开发和贡献

### 添加新技能
1. 在`skills/`目录下创建技能文件夹
2. 创建`SKILL.md`文件并按标准格式编写
3. 重启应用或调用`reload_skills()`方法

### 扩展存储后端
继承`SkillStorageBackend`类并实现相应方法。

## 📚 相关资源

- [Anthropic Agent Skills官方文档](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
- [Claude Skills最佳实践](https://docs.anthropic.com/en/docs/build-with-claude/skills)
- [Agent Skills GitHub仓库](https://github.com/anthropics/skills)