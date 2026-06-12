"""
Image Processing Module for PDFs.
Extracts images from PDFs and processes them using GPT-4 Vision.
"""

import base64
import io
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import fitz  # PyMuPDF
from openai import OpenAI

from src.core.config import settings

# Initialize OpenAI client
client = OpenAI(api_key=settings.OPENAI_API_KEY)

# Vision model for image analysis
VISION_MODEL = "gpt-4o-mini"  # gpt-4o-mini has vision capabilities


def extract_images_from_pdf(pdf_path: Path) -> List[Dict]:
    """
    Extract images from a PDF file.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        List of dicts containing image data and metadata
    """
    images = []
    
    try:
        doc = fitz.open(pdf_path)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                try:
                    # Get the image
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    
                    if base_image:
                        image_bytes = base_image["image"]
                        image_ext = base_image["ext"]
                        
                        # Only process common image formats
                        if image_ext.lower() in ["png", "jpg", "jpeg", "gif", "webp"]:
                            # Convert to base64
                            image_base64 = base64.b64encode(image_bytes).decode("utf-8")
                            
                            images.append({
                                "page": page_num + 1,
                                "index": img_index + 1,
                                "extension": image_ext,
                                "base64": image_base64,
                                "size": len(image_bytes)
                            })
                            
                except Exception as e:
                    print(f"Error extracting image {img_index} from page {page_num + 1}: {e}")
                    continue
        
        doc.close()
        print(f"Extracted {len(images)} images from {pdf_path.name}")
        
    except Exception as e:
        print(f"Error processing PDF {pdf_path}: {e}")
    
    return images


def analyze_image_with_vision(image_base64: str, image_ext: str, context: str = "") -> Optional[str]:
    """
    Analyze an image using GPT-4 Vision.
    
    Args:
        image_base64: Base64 encoded image
        image_ext: Image file extension
        context: Optional context about the document
        
    Returns:
        Description of the image content
    """
    try:
        # Determine MIME type
        mime_type = f"image/{image_ext.lower()}"
        if image_ext.lower() == "jpg":
            mime_type = "image/jpeg"
        
        # Create the vision request
        response = client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert at analyzing images and extracting information from them.
Your task is to describe the image content in detail, including:
- Any text visible in the image
- Diagrams, charts, or graphs and their meaning
- Key visual elements and their relationships
- Any data, numbers, or statistics shown
- The overall purpose or message of the image

Provide a comprehensive description that would allow someone to understand the image content without seeing it."""
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Please analyze this image and describe its contents in detail.{' Context: ' + context if context else ''}"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_base64}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1000
        )
        
        description = response.choices[0].message.content.strip()
        return description
        
    except Exception as e:
        print(f"Error analyzing image with vision: {e}")
        return None


def process_pdf_images(pdf_path: Path) -> List[Dict]:
    """
    Extract and analyze all images from a PDF.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        List of dicts containing image descriptions and metadata
    """
    processed_images = []
    
    # Extract images from PDF
    images = extract_images_from_pdf(pdf_path)
    
    if not images:
        print(f"No images found in {pdf_path.name}")
        return processed_images
    
    print(f"Analyzing {len(images)} images from {pdf_path.name} with GPT-4 Vision...")
    
    for i, img_data in enumerate(images):
        print(f"  Processing image {i + 1}/{len(images)} (Page {img_data['page']})...")
        
        # Skip very small images (likely icons or decorative elements)
        if img_data["size"] < 5000:  # Less than 5KB
            print(f"    Skipping small image ({img_data['size']} bytes)")
            continue
        
        # Analyze with vision
        description = analyze_image_with_vision(
            img_data["base64"],
            img_data["extension"],
            context=f"This image is from page {img_data['page']} of the document: {pdf_path.name}"
        )
        
        if description:
            processed_images.append({
                "source": pdf_path.name,
                "page": img_data["page"],
                "image_index": img_data["index"],
                "description": description
            })
            print(f"    ✓ Analyzed successfully")
        else:
            print(f"    ✗ Failed to analyze")
    
    print(f"Successfully processed {len(processed_images)} images from {pdf_path.name}")
    return processed_images


def create_image_documents(processed_images: List[Dict]) -> List[str]:
    """
    Create document text from processed images for embedding.
    
    Args:
        processed_images: List of processed image data
        
    Returns:
        List of text descriptions suitable for embedding
    """
    documents = []
    
    for img in processed_images:
        doc_text = f"""[Image from {img['source']}, Page {img['page']}]

{img['description']}

---"""
        documents.append(doc_text)
    
    return documents
