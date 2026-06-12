"""
Site Monitor Module.
Periodically checks the configured websites for changes.
If a change is detected, it triggers the document ingestion pipeline.
"""

import os
import hashlib
import asyncio
from pathlib import Path
from src.core.config import settings
from src.services.ingestion_service import run_ingestion

HASH_FILE_PATH = settings.DATA_FOLDER / "site_hash.txt"

def get_website_hash() -> str:
    """
    Perform a deep crawl of the configured websites to generate a hash.
    Checks all pages (up to 30) to guarantee any sub-page changes trigger an update.
    """
    from src.services.ingestion_service import crawl_deep
    
    combined_content = ""
    
    for url in settings.WEBSITES_TO_SCRAPE:
        try:
            print(f"Checking for deep updates on: {url} (up to 30 pages)")
            docs = asyncio.run(crawl_deep(url, max_pages=30))
            for doc in docs:
                combined_content += doc.page_content
        except Exception as e:
            print(f"Error deep checking {url}: {e}")
    
    # Generate SHA-256 hash of the content
    if not combined_content:
        return ""
    
    return hashlib.sha256(combined_content.encode('utf-8')).hexdigest()

def check_for_updates():
    """
    Check if the website content has changed since the last check.
    If it has, trigger the ingestion pipeline.
    """
    print("\n[Site Monitor] Starting scheduled website check...")
    
    if not settings.WEBSITES_TO_SCRAPE:
        print("[Site Monitor] No websites configured to monitor.")
        return

    current_hash = get_website_hash()
    
    if not current_hash:
        print("[Site Monitor] Failed to retrieve website content. Skipping update.")
        return
        
    previous_hash = ""
    if HASH_FILE_PATH.exists():
        with open(HASH_FILE_PATH, "r", encoding="utf-8") as f:
            previous_hash = f.read().strip()
            
    if current_hash != previous_hash:
        print("[Site Monitor] 🚨 Website changes detected! Triggering ingestion pipeline...")
        
        # Save the new hash first
        with open(HASH_FILE_PATH, "w", encoding="utf-8") as f:
            f.write(current_hash)
            
        success = run_ingestion(process_images=False)
        if success:
            print("[Site Monitor] ✅ Knowledge base updated successfully.")
        else:
            print("[Site Monitor] ❌ Failed to update knowledge base.")
            # Rollback hash if ingestion failed so it tries again next time
            if previous_hash:
                with open(HASH_FILE_PATH, "w", encoding="utf-8") as f:
                    f.write(previous_hash)
            else:
                HASH_FILE_PATH.unlink(missing_ok=True)
    else:
        print("[Site Monitor] No changes detected. Knowledge base is up to date.")

if __name__ == "__main__":
    check_for_updates()
