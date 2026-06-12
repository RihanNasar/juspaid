"""
Conversation Memory Module.
Handles storing and retrieving conversation history per user.
"""

import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from openai import OpenAI

from src.core.config import settings


class ConversationMemory:
    """
    Manages conversation history for each user.
    Stores conversations as JSON files for persistence across bot restarts.
    Supports both Telegram (int) and WhatsApp (str like 'wa_919876543210') user IDs.
    """
    
    def __init__(self, user_id):
        """
        Initialize conversation memory for a specific user.
        
        Args:
            user_id: User ID (int for Telegram, str like 'wa_xxx' for WhatsApp)
        """
        self.user_id = user_id
        self.file_path = Path(settings.CONVERSATIONS_PATH) / f"{user_id}.json"
        self.history: List[Dict] = []
        self.summary: str = ""
        self._load()
    
    def _load(self) -> None:
        """Load conversation history from file if it exists."""
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.history = data.get("messages", [])
                    self.summary = data.get("summary", "")
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading conversation for user {self.user_id}: {e}")
                self.history = []
                self.summary = ""
    
    def _save(self) -> None:
        """Save conversation history to file."""
        try:
            data = {
                "user_id": self.user_id,
                "last_updated": datetime.now().isoformat(),
                "summary": self.summary,
                "messages": self.history
            }
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Error saving conversation for user {self.user_id}: {e}")
    
    def _summarize_messages(self, messages_to_summarize: List[Dict]) -> str:
        """Use LLM to generate or update the rolling summary."""
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        new_lines = []
        for msg in messages_to_summarize:
            role = "User" if msg["role"] == "user" else "Assistant"
            new_lines.append(f"{role}: {msg['content']}")
        new_text = "\n".join(new_lines)
        
        prompt = f"""You are an AI tasked with maintaining a rolling summary of a conversation between a User and a property specialist.
Your goal is to maintain a concise summary of the user's intent, budget, preferences, and what has already been discussed.

PREVIOUS SUMMARY:
{self.summary if self.summary else "No previous summary exists."}

NEW MESSAGES TO ADD TO SUMMARY:
{new_text}

INSTRUCTIONS:
Update the PREVIOUS SUMMARY to incorporate the key points from the NEW MESSAGES.
Keep the summary concise but highly detailed so important context is not forgotten.
Only output the new summary text. Do not output anything else.
"""
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=500
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error generating summary: {e}")
            return self.summary

    def add_message(self, role: str, content: str) -> None:
        """
        Add a message to the conversation history.
        
        Args:
            role: Either "user" or "assistant"
            content: The message content
        """
        self.history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        # When history exceeds limit, summarize the oldest 4 messages (2 full exchanges)
        max_messages = settings.MAX_CONVERSATION_HISTORY * 2
        if len(self.history) > max_messages:
            num_to_summarize = 4
            messages_to_summarize = self.history[:num_to_summarize]
            
            # Generate new rolling summary
            self.summary = self._summarize_messages(messages_to_summarize)
            
            # Keep the newest remaining messages
            self.history = self.history[num_to_summarize:]
        
        self._save()
    
    def get_history(self) -> List[Dict]:
        """
        Get the conversation history formatted for OpenAI API.
        
        Returns:
            List of message dicts with 'role' and 'content' keys
        """
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in self.history
        ]
    
    def get_context_string(self) -> str:
        """
        Get the conversation history as a formatted string.
        Useful for including in prompts.
        
        Returns:
            Formatted string of conversation history
        """
        if not self.history:
            return ""
        
        lines = []
        for msg in self.history:
            role = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content']}")
        
        return "\n".join(lines)
    
    def clear(self) -> None:
        """Clear all conversation history for this user."""
        self.history = []
        self.summary = ""
        self._save()
    
    def __len__(self) -> int:
        """Return the number of messages in history."""
        return len(self.history)


# Cache for conversation memory instances
_memory_cache: Dict[int, ConversationMemory] = {}


def get_memory(user_id: int) -> ConversationMemory:
    """
    Get or create a conversation memory instance for a user.
    
    Args:
        user_id: Telegram user ID
        
    Returns:
        ConversationMemory instance for the user
    """
    if user_id not in _memory_cache:
        _memory_cache[user_id] = ConversationMemory(user_id)
    return _memory_cache[user_id]


def clear_memory(user_id: int) -> None:
    """
    Clear conversation memory for a user.
    
    Args:
        user_id: Telegram user ID
    """
    memory = get_memory(user_id)
    memory.clear()
    # Remove from cache to force reload on next access
    if user_id in _memory_cache:
        del _memory_cache[user_id]
