"""
Telegram RAG Bot - Main Entry Point.
Run this script to start the Telegram bot.

Usage:
    python main.py
"""

import sys
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.bot.telegram_bot import run_bot
from src.services.rag_service import check_vector_store_status


def main():
    """Main entry point for the Telegram RAG Bot."""
    print("\n" + "=" * 60)
    print("TELEGRAM RAG BOT")
    print("=" * 60 + "\n")
    
    # Check vector store status
    status = check_vector_store_status()
    
    if status["available"]:
        print(f"✅ Vector store: {status['message']}")
    else:
        print(f"⚠️  Vector store: {status['message']}")
        print("\nThe bot will still work, but document-based answers won't be available.")
        print("Run 'python ingest.py' to load documents into the vector store.\n")
    
    print("Starting bot...\n")
    
    # Run the bot
    run_bot()


if __name__ == "__main__":
    main()
