# KnowledgeHubAI - 企业知识库问答系统

[![Python Version](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code Style](https://img.shields.io/badge/code%20style-black-black)](https://github.com/psf/black)

基于LangGraph和LlamaIndex构建的企业级RAG问答系统，支持多模态文档处理、智能问答和实时监控。

## 🚀 核心特性

- **智能文档处理**: 支持Word、PDF、PPT、Excel等多种格式
- **双模型路由**: 自动识别问题复杂度，智能选择Qwen-Flash或Qwen-Max
- **多向量库支持**: PGVector和ChromaDB可配置切换
- **结构化存储**: Elasticsearch 8.0存储QA问答对
- **相关性过滤**: 智能过滤低相关度召回内容
- **流式响应**: SSE实时流式输出
- **完整监控**: Phoenix集成，全面的性能追踪
- **容器化部署**: Docker一键部署，支持本地运行

## 🏗️ 系统架构

详细架构设计请参考 [系统架构设计文档](docs/architecture_design.md)

## 📦 快速开始

详细部署指南请参考 [部署指南](docs/deployment_guide.md)

## 🏗️ 技术架构详解

### 1. Prompt 设计原则

**为什么选择使用Skills的方式设计Prompt**：

Skills架构带来了多重核心优势：

1. **高度复用性**：相同的技能可以在不同业务场景下重复使用，大幅降低开发和维护成本，避免重复造轮子

2. **灵活易修改**：业务方可以直接编辑skill.md配置文件来调整Prompt策略，无需修改核心代码，实现业务与技术的解耦

3. **便于共享协作**：标准化的技能描述格式利于团队间知识传承和最佳实践共享，形成可复用的知识资产

4. **动态场景适配**：同一节点在不同业务场景下可以加载不同的Prompt模板，有效减少上下文污染，提升回答准确性

5. **增强工具稳定性**：通过技能抽象层统一管理Prompt逻辑，提升工具使用的可靠性和输出一致性

**Prompt调优经验总结**：

- **保持简洁明了**：避免冗长复杂的指令，突出核心要求
- **避免模糊表述**：使用具体明确的指导语言，减少歧义
- **消除内容冲突**：确保各项要求之间逻辑一致，避免相互矛盾
- **注重角色定位**：明确Agent的专业角色和职责边界
- **强化约束条件**：设定清晰的回答边界和质量标准

### 2. 关键技术选型说明

#### 为什么选择 LangChain
LangChain 在上下文管理和状态管理方面设计优秀，这对我们系统至关重要：
• **上下文管理直接影响意图识别准确性** - 优秀的上下文管理能够更好地理解用户真实意图
• **良好的状态管理支撑多轮对话连续性** - 确保对话历史的完整性和连贯性
• **即使面对大量信息输入，也能保证模型输出稳定性** - 防止上下文溢出导致的性能下降
• **提供成熟的 Memory 管理机制** - 便于扩展复杂的多轮对话场景

#### 为什么采用 Skills 方式设计 Prompt
Skills 架构带来多重优势：
• **复用性强**：相同技能可在不同场景下重复使用，降低开发成本
• **易于修改**：业务方可以直接调整 skill.md 文件，无需修改代码
• **便于共享**：标准化的技能描述格式利于团队协作和知识传承
• **动态加载**：同一节点在不同场景下使用不同 Prompt，有效减少上下文污染
• **增强稳定性**：通过技能抽象提升工具使用的可靠性和一致性

#### 支持 10 万 QPS 的架构方案
采用 Temporal + Kubernetes 组合方案：
• **Temporal 负责节点注册与任务分配调度** - 提供可靠的分布式任务编排
• **Kubernetes 实现自动扩缩容** - 在流量高峰时紧急扩展，低峰时自动收缩
• **通过 API 网关或 Zookeeper 实现负载均衡** - 确保请求均匀分布到各节点
• **采用削峰填谷策略** - 平滑处理突发流量，避免系统过载
• **结合 Milvus 向量检索** - 使用 Milvus 作为高性能向量数据库，支持大规模向量检索

#### 防幻觉机制
系统采用多层次防幻觉策略：
• **数据层面**：严格的质量控制和来源验证
• **检索层面**：相关性阈值过滤和上下文窗口优化
• **生成层面**：基于证据的回答生成和置信度评估
• **验证层面**：答案溯源和用户反馈闭环

#### Embedding 模型平滑迁移方案

**核心考量**：迁移过程中需要考虑向量维度兼容性问题。例如PGVector最高支持2048维，而Milvus无此限制。

**迁移策略**：
1. **维度兼容情况**：编写脚本进行向量数据迁移
2. **维度不兼容情况**：需要重新生成向量，确保数据一致性
3. **渐进式切换**：通过双写和混合检索实现平滑过渡
4. **实时监控**：建立完善的监控告警体系保障迁移过程稳定

## 📚 文档

- [系统架构设计](docs/architecture_design.md)
- [部署指南](docs/deployment_guide.md)
- [API接口文档](docs/api_documentation.md)
- [配置说明](docs/configuration.md)

## 🔧 开发指南

### 代码结构
```
src/
├── knowledge_hub_ai/
│   ├── core/          # 核心引擎
│   ├── providers/     # 抽象提供者实现
│   ├── nodes/         # LangGraph节点
│   ├── services/      # 业务服务
│   ├── api/           # API接口
│   ├── config/        # 配置管理
│   └── monitoring/    # 监控集成
```

### 运行测试
```bash
# 单元测试
pytest tests/unit/

# 集成测试
pytest tests/integration/

# 代码覆盖率
pytest --cov=src tests/
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

本项目采用MIT许可证 - 查看[LICENSE](LICENSE)文件了解详情。

## 📞 联系我们

如有问题，请联系：team@knowledgehub.ai