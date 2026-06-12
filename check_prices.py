import fitz  # PyMuPDF
import re
from pathlib import Path

DOCS_DIR = Path("e:/builds/juspaid/tgbot/docs")

def extract_pricing_info():
    pdf_files = list(DOCS_DIR.glob("*.pdf"))
    
    keywords = ["price", "cost", "rate", "investment", "crore", "lakh", "million", "rupee", "Rs.", "₹"]
    
    print(f"Scanning {len(pdf_files)} PDF files for pricing information...\n")
    
    for pdf_path in pdf_files:
        print(f"--- Document: {pdf_path.name} ---")
        try:
            doc = fitz.open(pdf_path)
            found_info = False
            
            for page_num, page in enumerate(doc):
                text = page.get_text()
                
                # Check for keywords
                if any(keyword.lower() in text.lower() for keyword in keywords):
                    # Try to extract context around numbers
                    lines = text.split('\n')
                    for i, line in enumerate(lines):
                        if any(keyword.lower() in line.lower() for keyword in keywords):
                            print(f"Page {page_num + 1}: {line.strip()}")
                            # Print surrounding lines for context
                            if i > 0: print(f"    Context: {lines[i-1].strip()}")
                            if i < len(lines) - 1: print(f"    Context: {lines[i+1].strip()}")
                            print("-" * 30)
                            found_info = True
            
            if not found_info:
                print("No obvious pricing information found.")
            print("\n")
            
        except Exception as e:
            print(f"Error reading {pdf_path.name}: {e}")

if __name__ == "__main__":
    extract_pricing_info()
