"""Providers模块初始化文件"""

# 导入所有提供者类
from .base import ProviderFactory
from .mock_llm_provider import MockLLMProvider
from .qwen_provider import QwenProvider
from .gemini_provider import GeminiProvider
from .claude_provider import ClaudeProvider
from .sentence_transformer_provider import SentenceTransformerProvider
from .openai_embedding_provider import OpenAIEmbeddingProvider
from .chroma_store import ChromaStore
from .pgvector_store import PGVectorStore
from .cohere_rerank_provider import CohereRerankProvider
from .sentence_transformer_rerank_provider import SentenceTransformerRerankProvider

# 注册内置提供者
ProviderFactory.register("mock", MockLLMProvider)
ProviderFactory.register("qwen", QwenProvider)
ProviderFactory.register("gemini", GeminiProvider)
ProviderFactory.register("claude", ClaudeProvider)
ProviderFactory.register("sentence_transformers", SentenceTransformerProvider)
ProviderFactory.register("openai", OpenAIEmbeddingProvider)
ProviderFactory.register("chroma", ChromaStore)
ProviderFactory.register("pgvector", PGVectorStore)
# 重排序提供者已在各自文件中自动注册

# 导出主要类
__all__ = [
    'ProviderFactory',
    'MockLLMProvider',
    'QwenProvider',
    'GeminiProvider',
    'ClaudeProvider',
    'SentenceTransformerProvider',
    'OpenAIEmbeddingProvider',
    'ChromaStore',
    'PGVectorStore'
]