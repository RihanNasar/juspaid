"""
Scheduler Module.
Runs background jobs like checking for website updates.
Run this script alongside the bots (e.g., in a separate terminal or Docker container).
"""

import sys
from pathlib import Path
import time
import schedule

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.services.site_monitor import check_for_updates

def run_scheduler():
    print("\n" + "=" * 60)
    print("STARTING BACKGROUND SCHEDULER")
    print("=" * 60)
    
    # Run once immediately on startup
    print("\nRunning initial website check...")
    check_for_updates()
    
    # Schedule the job to run every 48 hours
    schedule.every(48).hours.do(check_for_updates)
    
    print("\n[Scheduler] Scheduled to check for updates every 48 hours.")
    print("[Scheduler] Press Ctrl+C to exit.\n")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60) # Sleep for a minute between checks
    except KeyboardInterrupt:
        print("\n[Scheduler] Stopping...")
        sys.exit(0)

if __name__ == "__main__":
    run_scheduler()
