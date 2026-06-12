"""
Admin Script - View All Conversations
Run this script to see who has messaged your bot and what they said.

Usage:
    python view_conversations.py
"""

import json
import os
from pathlib import Path
from datetime import datetime

# Conversations folder
settings.CONVERSATIONS_PATH = Path(__file__).parent / "conversations"


def format_timestamp(ts_str):
    """Format ISO timestamp to readable format."""
    try:
        dt = datetime.fromisoformat(ts_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return ts_str


def view_all_conversations():
    """Display all conversations from all users."""
    
    if not settings.CONVERSATIONS_PATH.exists():
        print("No conversations folder found.")
        return
    
    json_files = list(settings.CONVERSATIONS_PATH.glob("*.json"))
    
    if not json_files:
        print("No conversations found yet.")
        return
    
    print("\n" + "=" * 70)
    print("📊 JUSPAID BOT - CONVERSATION HISTORY")
    print("=" * 70)
    print(f"\nTotal Users: {len(json_files)}")
    print("-" * 70)
    
    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            user_id = data.get("user_id", json_file.stem)
            last_updated = data.get("last_updated", "Unknown")
            messages = data.get("messages", [])
            
            print(f"\n👤 User ID: {user_id}")
            print(f"📅 Last Active: {format_timestamp(last_updated)}")
            print(f"💬 Total Messages: {len(messages)}")
            print("-" * 50)
            
            for msg in messages:
                role = msg.get("role", "unknown")
                content = msg.get("content", "")
                timestamp = msg.get("timestamp", "")
                
                # Truncate long messages
                if len(content) > 200:
                    content = content[:200] + "..."
                
                if role == "user":
                    print(f"\n  🗣️  USER ({format_timestamp(timestamp)}):")
                    print(f"      {content}")
                else:
                    print(f"\n  🤖 BOT ({format_timestamp(timestamp)}):")
                    print(f"      {content}")
            
            print("\n" + "=" * 70)
            
        except Exception as e:
            print(f"Error reading {json_file.name}: {e}")
    
    print("\n✅ End of conversation history.\n")


def view_summary():
    """Display summary of all users and message counts."""
    
    if not settings.CONVERSATIONS_PATH.exists():
        print("No conversations folder found.")
        return
    
    json_files = list(settings.CONVERSATIONS_PATH.glob("*.json"))
    
    if not json_files:
        print("No conversations found yet.")
        return
    
    print("\n" + "=" * 70)
    print("📊 JUSPAID BOT - USER SUMMARY")
    print("=" * 70)
    print(f"\n{'User ID':<20} {'Messages':<12} {'Last Active':<25}")
    print("-" * 70)
    
    total_messages = 0
    
    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            user_id = str(data.get("user_id", json_file.stem))
            last_updated = format_timestamp(data.get("last_updated", "Unknown"))
            messages = data.get("messages", [])
            user_messages = len([m for m in messages if m.get("role") == "user"])
            
            total_messages += user_messages
            
            print(f"{user_id:<20} {user_messages:<12} {last_updated:<25}")
            
        except Exception as e:
            print(f"Error: {json_file.name} - {e}")
    
    print("-" * 70)
    print(f"{'TOTAL':<20} {total_messages:<12}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--summary":
        view_summary()
    else:
        print("\nOptions:")
        print("  1. View Summary (user counts)")
        print("  2. View All Conversations (full messages)")
        print("  3. Exit")
        
        choice = input("\nEnter choice (1/2/3): ").strip()
        
        if choice == "1":
            view_summary()
        elif choice == "2":
            view_all_conversations()
        else:
            print("Exiting.")
