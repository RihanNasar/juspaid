"""
WhatsApp RAG Bot - Main Entry Point.
Run this script to start the WhatsApp bot webhook server.

Usage:
    python whatsapp_main.py

Note: This requires a public webhook URL. Use ngrok for local development:
    ngrok http 5000
"""

import sys
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.api.whatsapp_routes import run_whatsapp_bot
from src.services.rag_service import check_vector_store_status


def main():
    """Main entry point for the WhatsApp RAG Bot."""
    print("\n" + "=" * 60)
    print("WHATSAPP RAG BOT")
    print("=" * 60 + "\n")
    
    # Check vector store status
    status = check_vector_store_status()
    
    if status["available"]:
        print(f"✅ Vector store: {status['message']}")
    else:
        print(f"⚠️  Vector store: {status['message']}")
        print("\nThe bot will still work, but document-based answers won't be available.")
        print("Run 'python ingest.py' to load documents into the vector store.\n")
    
    print("Starting WhatsApp bot webhook server...\n")
    print("💡 TIP: Use ngrok to expose your local server:")
    print("   ngrok http 5000")
    print("\n   Then configure your webhook URL in Meta Developer Console.\n")
    
    # Run the bot
    run_whatsapp_bot()


if __name__ == "__main__":
    main()
