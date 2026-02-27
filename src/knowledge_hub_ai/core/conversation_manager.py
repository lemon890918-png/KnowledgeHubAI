"""对话历史管理器"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """消息数据类"""
    role: str  # user, assistant, system
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    message_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.message_id:
            import uuid
            self.message_id = str(uuid.uuid4())


@dataclass
class Conversation:
    """对话数据类"""
    session_id: str
    messages: List[Message] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, message: Message):
        """添加消息"""
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_recent_messages(self, limit: int = 10) -> List[Message]:
        """获取最近的消息"""
        return self.messages[-limit:] if self.messages else []
    
    def get_context_window(self, max_tokens: int = 2000) -> List[Message]:
        """获取上下文窗口内的消息"""
        # 简单的字符数估算，实际应该基于token计算
        context_messages = []
        total_chars = 0
        
        # 从最新消息开始向前遍历
        for message in reversed(self.messages):
            message_chars = len(message.content)
            if total_chars + message_chars > max_tokens * 4:  # 粗略估算
                break
            context_messages.append(message)
            total_chars += message_chars
        
        return list(reversed(context_messages))  # 保持时间顺序
    
    def clear_history(self):
        """清空对话历史"""
        self.messages.clear()
        self.updated_at = datetime.utcnow()


class ConversationManager:
    """对话管理器"""
    
    def __init__(self, storage_path: Optional[str] = None):
        self.conversations: Dict[str, Conversation] = {}
        self.storage_path = Path(storage_path or "./data/conversations")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._load_conversations()
    
    def create_conversation(self, session_id: Optional[str] = None) -> str:
        """创建新的对话"""
        if not session_id:
            import uuid
            session_id = str(uuid.uuid4())
        
        if session_id not in self.conversations:
            conversation = Conversation(session_id=session_id)
            self.conversations[session_id] = conversation
            logger.info(f"Created new conversation: {session_id}")
        
        return session_id
    
    def get_conversation(self, session_id: str) -> Optional[Conversation]:
        """获取对话"""
        return self.conversations.get(session_id)
    
    def add_message(self, session_id: str, role: str, content: str, 
                   metadata: Dict[str, Any] = None) -> str:
        """添加消息到对话"""
        conversation = self.get_conversation(session_id)
        if not conversation:
            session_id = self.create_conversation(session_id)
            conversation = self.conversations[session_id]
        
        message = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        
        conversation.add_message(message)
        self._save_conversation(conversation)
        
        logger.debug(f"Added {role} message to conversation {session_id}")
        return message.message_id
    
    def get_context_messages(self, session_id: str, max_tokens: int = 2000) -> List[Dict[str, str]]:
        """获取上下文消息（适合传递给LLM的格式）"""
        conversation = self.get_conversation(session_id)
        if not conversation:
            return []
        
        context_messages = conversation.get_context_window(max_tokens)
        
        return [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in context_messages
        ]
    
    def get_recent_messages(self, session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """获取最近的消息"""
        conversation = self.get_conversation(session_id)
        if not conversation:
            return []
        
        recent_messages = conversation.get_recent_messages(limit)
        
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "message_id": msg.message_id
            }
            for msg in recent_messages
        ]
    
    def clear_conversation(self, session_id: str):
        """清空对话历史"""
        conversation = self.get_conversation(session_id)
        if conversation:
            conversation.clear_history()
            self._save_conversation(conversation)
            logger.info(f"Cleared conversation: {session_id}")
    
    def delete_conversation(self, session_id: str) -> bool:
        """删除对话"""
        if session_id in self.conversations:
            # 删除存储文件
            file_path = self.storage_path / f"{session_id}.json"
            if file_path.exists():
                file_path.unlink()
            
            del self.conversations[session_id]
            logger.info(f"Deleted conversation: {session_id}")
            return True
        return False
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """列出所有对话"""
        return [
            {
                "session_id": conv.session_id,
                "message_count": len(conv.messages),
                "created_at": conv.created_at.isoformat(),
                "updated_at": conv.updated_at.isoformat()
            }
            for conv in self.conversations.values()
        ]
    
    def _save_conversation(self, conversation: Conversation):
        """保存对话到文件"""
        try:
            file_path = self.storage_path / f"{conversation.session_id}.json"
            
            # 转换为可序列化的格式
            conv_data = {
                "session_id": conversation.session_id,
                "messages": [
                    {
                        "role": msg.role,
                        "content": msg.content,
                        "timestamp": msg.timestamp.isoformat(),
                        "message_id": msg.message_id,
                        "metadata": msg.metadata
                    }
                    for msg in conversation.messages
                ],
                "created_at": conversation.created_at.isoformat(),
                "updated_at": conversation.updated_at.isoformat(),
                "metadata": conversation.metadata
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(conv_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save conversation {conversation.session_id}: {e}")
    
    def _load_conversations(self):
        """从文件加载对话"""
        try:
            for file_path in self.storage_path.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        conv_data = json.load(f)
                    
                    # 转换回Conversation对象
                    messages = [
                        Message(
                            role=msg_data["role"],
                            content=msg_data["content"],
                            timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                            message_id=msg_data["message_id"],
                            metadata=msg_data.get("metadata", {})
                        )
                        for msg_data in conv_data["messages"]
                    ]
                    
                    conversation = Conversation(
                        session_id=conv_data["session_id"],
                        messages=messages,
                        created_at=datetime.fromisoformat(conv_data["created_at"]),
                        updated_at=datetime.fromisoformat(conv_data["updated_at"]),
                        metadata=conv_data.get("metadata", {})
                    )
                    
                    self.conversations[conversation.session_id] = conversation
                    
                except Exception as e:
                    logger.warning(f"Failed to load conversation from {file_path}: {e}")
                    continue
            
            logger.info(f"Loaded {len(self.conversations)} conversations")
            
        except Exception as e:
            logger.error(f"Failed to load conversations: {e}")

# 全局实例
conversation_manager = ConversationManager()


def get_conversation_manager() -> ConversationManager:
    """获取全局对话管理器实例"""
    return conversation_manager