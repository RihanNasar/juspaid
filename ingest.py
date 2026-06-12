"""
Document Ingestion Script.
Run this script to load documents into the vector store.

Usage:
    python ingest.py                 # PDF text + website scrape (images skipped)
    python ingest.py --with-images   # Also process PDF images via GPT-4 Vision
"""

import sys
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.services.ingestion_service import run_ingestion
from src.core.config import settings


def main():
    """Run the document ingestion process."""
    print("\n" + "=" * 60)
    print("TELEGRAM RAG BOT - DOCUMENT INGESTION")
    print("=" * 60 + "\n")

    process_images = False
    if "--with-images" in sys.argv:
        process_images = True
        print("PDF image processing enabled (--with-images flag)")
    elif "--no-images" in sys.argv:
        process_images = False
        print("PDF image processing disabled (--no-images flag)")

    docs_path = Path(settings.DOCS_FOLDER)
    if not docs_path.exists():
        print(f"Creating docs folder at: {docs_path}")
        docs_path.mkdir(parents=True, exist_ok=True)

    pdf_count = len(list(docs_path.glob("*.pdf")))
    txt_count = len(list(docs_path.glob("*.txt")))

    if pdf_count == 0 and txt_count == 0:
        print(f"No documents found in: {docs_path}")
        print("\nPlease add PDF or TXT files to the docs folder and run this script again.")
        print("\nSupported formats:")
        print("  • PDF files (.pdf) - text extracted; images skipped unless --with-images")
        print("  • Text files (.txt)")
        return False

    print(f"Documents folder: {docs_path}")
    print(f"Found: {pdf_count} PDF files, {txt_count} TXT files")

    if process_images and pdf_count > 0:
        print("\nPDF image processing is ENABLED (GPT-4 Vision)")
        print("This may take several minutes.\n")
    elif pdf_count > 0:
        print("\nPDF text only — image processing skipped.\n")

    success = run_ingestion(process_images=process_images)

    if success:
        print("\nIngestion completed successfully!")
        print("You can now start the bot with: uv run main.py")
    else:
        print("\nIngestion failed. Please check the errors above.")

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
