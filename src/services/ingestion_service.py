"""
Document Ingestion Module.
Handles loading, chunking, and embedding documents into ChromaDB.
Now includes image extraction and GPT-4 Vision processing.
"""

import hashlib
import os
import shutil
from pathlib import Path
from typing import List, Set
import asyncio
from urllib.parse import urlparse
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from src.core.config import settings
from src.services.image_processor import process_pdf_images, create_image_documents
import json
from openai import OpenAI
from src.schemas.key_facts_models import KeyFacts

SCRAPED_WEBSITES_PATH = settings.DATA_FOLDER / "scraped_websites"


def reset_vector_store() -> None:
    """
    Delete the existing ChromaDB directory so the next ingestion fully
    replaces old embeddings instead of appending duplicate chunks.
    """
    chroma_path = Path(settings.CHROMA_DB_PATH)
    if chroma_path.exists():
        print(f"Resetting vector store at: {chroma_path}")
        shutil.rmtree(chroma_path)
    chroma_path.mkdir(parents=True, exist_ok=True)


def save_scraped_websites(documents: List[Document]) -> None:
    """
    Persist the latest website crawl to disk, replacing any previous scrape.
    """
    website_docs = [d for d in documents if d.metadata.get("type") == "website_scrape"]
    if not website_docs:
        return

    if SCRAPED_WEBSITES_PATH.exists():
        shutil.rmtree(SCRAPED_WEBSITES_PATH)
    SCRAPED_WEBSITES_PATH.mkdir(parents=True, exist_ok=True)

    for doc in website_docs:
        url = doc.metadata.get("source", "unknown")
        url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        safe_name = f"{url_hash}.md"
        file_path = SCRAPED_WEBSITES_PATH / safe_name
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"<!-- source: {url} -->\n\n")
            f.write(doc.page_content)

    print(f"Saved {len(website_docs)} scraped pages to {SCRAPED_WEBSITES_PATH}")


def get_embeddings() -> OpenAIEmbeddings:
    """Create and return OpenAI embeddings instance."""
    return OpenAIEmbeddings(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_EMBEDDING_MODEL
    )


def load_documents() -> List[Document]:
    """
    Load all documents from the docs folder.
    Supports PDF and TXT files.
    """
    documents = []
    docs_path = Path(settings.DOCS_FOLDER)
    
    if not docs_path.exists():
        print(f"Documents folder not found: {docs_path}")
        return documents
    
    # Get all supported files
    pdf_files = list(docs_path.glob("*.pdf"))
    txt_files = list(docs_path.glob("*.txt"))
    
    print(f"Found {len(pdf_files)} PDF files and {len(txt_files)} TXT files")
    
    # Load PDF files
    for pdf_file in pdf_files:
        try:
            print(f"Loading PDF: {pdf_file.name}")
            loader = PyPDFLoader(str(pdf_file))
            documents.extend(loader.load())
        except Exception as e:
            print(f"Error loading {pdf_file.name}: {e}")
    
    # Load TXT files
    for txt_file in txt_files:
        try:
            print(f"Loading TXT: {txt_file.name}")
            loader = TextLoader(str(txt_file), encoding="utf-8")
            documents.extend(loader.load())
        except Exception as e:
            print(f"Error loading {txt_file.name}: {e}")
    
    print(f"Total text documents loaded: {len(documents)}")
    return documents


def load_images_from_pdfs() -> List[Document]:
    """
    Extract and process images from all PDFs using GPT-4 Vision.
    Returns documents containing image descriptions.
    """
    image_documents = []
    docs_path = Path(settings.DOCS_FOLDER)
    
    if not docs_path.exists():
        return image_documents
    
    pdf_files = list(docs_path.glob("*.pdf"))
    
    if not pdf_files:
        return image_documents
    
    print("\n" + "=" * 50)
    print("Processing PDF Images with GPT-4 Vision")
    print("=" * 50)
    
    for pdf_file in pdf_files:
        try:
            # Process images from this PDF
            processed_images = process_pdf_images(pdf_file)
            
            # Convert to document text
            image_texts = create_image_documents(processed_images)
            
            # Create LangChain documents
            for text in image_texts:
                doc = Document(
                    page_content=text,
                    metadata={
                        "source": str(pdf_file),
                        "type": "image_description"
                    }
                )
                image_documents.append(doc)
                
        except Exception as e:
            print(f"Error processing images from {pdf_file.name}: {e}")
    
    print(f"\nTotal image descriptions created: {len(image_documents)}")
    return image_documents


async def crawl_deep(base_url: str, max_pages: int = 30) -> List[Document]:
    """
    Deep crawl a website using crawl4ai and extract markdown.
    """
    from crawl4ai import AsyncWebCrawler
    
    documents = []
    visited: Set[str] = set()
    queue = [base_url]
    
    # Extract domain for checking internal links
    domain = urlparse(base_url).netloc
    
    async with AsyncWebCrawler(verbose=True) as crawler:
        while queue and len(visited) < max_pages:
            url = queue.pop(0)
            if url in visited:
                continue
                
            print(f"Crawling: {url}")
            visited.add(url)
            
            try:
                result = await crawler.arun(url=url)
                if result and result.markdown:
                    # Create document from the extracted markdown content
                    doc = Document(
                        page_content=result.markdown,
                        metadata={
                            "source": url,
                            "type": "website_scrape"
                        }
                    )
                    documents.append(doc)
                
                # Add new internal links to queue
                if result and hasattr(result, 'links') and isinstance(result.links, dict):
                    internal_links = result.links.get("internal", [])
                    for link_obj in internal_links:
                        href = link_obj.get("href")
                        # Basic validation to ensure it's on the same domain and not already visited
                        if href and href not in visited and urlparse(href).netloc == domain:
                            if href not in queue:
                                queue.append(href)
            except Exception as e:
                print(f"Error crawling {url}: {e}")
                
    return documents


def load_websites() -> List[Document]:
    """
    Load and deep scrape websites defined in configuration.
    """
    all_documents = []
    if not settings.WEBSITES_TO_SCRAPE:
        return all_documents
        
    print("\n" + "=" * 50)
    print("Crawling Websites Deeply with crawl4ai")
    print("=" * 50)
    
    for website in settings.WEBSITES_TO_SCRAPE:
        try:
            print(f"Starting deep crawl for: {website} (max 30 pages)")
            # Run the async crawler in a synchronous context
            docs = asyncio.run(crawl_deep(website, max_pages=30))
            all_documents.extend(docs)
        except Exception as e:
            print(f"Failed to crawl {website}: {e}")
            
    print(f"\nTotal website pages crawled: {len(all_documents)}")
    return all_documents


def chunk_documents(documents: List[Document]) -> List[Document]:
    """
    Split documents into smaller chunks for better retrieval.
    """
    if not documents:
        return []
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    chunks = text_splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunks from {len(documents)} documents")
    return chunks


def create_vector_store(chunks: List[Document]) -> Chroma:
    """
    Create or update the ChromaDB vector store with document chunks.
    """
    if not chunks:
        print("No chunks to process. Vector store not created.")
        return None
    
    embeddings = get_embeddings()
    
    print(f"Creating vector store at: {settings.CHROMA_DB_PATH}")

    # Always rebuild from scratch so PDF and website data replace prior runs.
    reset_vector_store()

    # Create vector store with persistence
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=settings.CHROMA_COLLECTION_NAME,
        persist_directory=str(settings.CHROMA_DB_PATH)
    )
    
    print(f"Vector store created with {len(chunks)} documents")
    return vector_store


def load_vector_store() -> Chroma:
    """
    Load an existing ChromaDB vector store.
    Returns None if the store doesn't exist or is empty.
    """
    embeddings = get_embeddings()
    
    try:
        vector_store = Chroma(
            collection_name=settings.CHROMA_COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(settings.CHROMA_DB_PATH)
        )
        
        # Check if collection has documents
        collection = vector_store._collection
        if collection.count() == 0:
            print("Vector store is empty. Please run ingestion first.")
            return None
        
        print(f"Loaded vector store with {collection.count()} documents")
        return vector_store
    except Exception as e:
        print(f"Error loading vector store: {e}")
        return None

def extract_key_facts(documents: List[Document]) -> None:
    """Extract key facts from scraped documents using OpenAI and save to JSON."""
    if not documents:
        return
        
    print("\nExtracting Key Facts from documents...")
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    # Annotate chunks with their source
    annotated_chunks = []
    for doc in documents:
        source = doc.metadata.get("source", "Unknown")
        doc_type = doc.metadata.get("type", "unknown")
        
        source_label = "Live Website" if "website" in doc_type or str(source).startswith("http") else "PDF Document"
        chunk = f"[SOURCE: {source_label} - {source}]\n{doc.page_content}"
        annotated_chunks.append(chunk)
    
    # Combine up to 80000 chars of text for extraction to stay within context limits
    combined_text = "\n\n---\n\n".join(annotated_chunks)[:80000]
    
    prompt = f"""
    Extract the key real estate project facts from the following documents.
    If a specific fact is not found anywhere, output 'Not specified'. 
    
    CRITICAL CONFLICT RESOLUTION RULE:
    If you find different numbers, facts, or prices between a [SOURCE: PDF Document] and a [SOURCE: Live Website], you MUST ALWAYS prioritize the information found on the Live Website. The Live Website is the absolute source of truth. Ignore outdated PDF facts if the website contradicts them.
    
    DOCUMENTS:
    {combined_text}
    """
    
    try:
        response = client.beta.chat.completions.parse(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": "You are a meticulous data extractor."},
                {"role": "user", "content": prompt}
            ],
            response_format=KeyFacts,
        )
        
        facts = response.choices[0].message.parsed
        
        # Save to file
        facts_path = Path(settings.DATA_FOLDER) / "key_facts.json"
        with open(facts_path, "w", encoding="utf-8") as f:
            f.write(facts.model_dump_json(indent=2))
            
        print(f"Successfully extracted and saved Key Facts to {facts_path}")
        
    except Exception as e:
        print(f"Error extracting Key Facts: {e}")


def run_ingestion(process_images: bool = True) -> bool:
    """
    Run the complete ingestion pipeline.
    
    Args:
        process_images: Whether to extract and process images from PDFs
        
    Returns:
        True if successful, False otherwise.
    """
    print("\n" + "=" * 60)
    print("STARTING DOCUMENT INGESTION")
    print("=" * 60 + "\n")
    
    all_documents = []
    
    # Step 1: Load text documents
    print("Step 1: Loading text documents...")
    documents = load_documents()
    all_documents.extend(documents)
    
    # Step 2: Process images from PDFs (optional but recommended)
    if process_images:
        print("\nStep 2: Processing images from PDFs...")
        image_documents = load_images_from_pdfs()
        all_documents.extend(image_documents)
    else:
        print("\nStep 2: Skipping image processing (disabled)")
        
    # Step 2.5: Load website data
    print("\nStep 2.5: Scraping websites...")
    website_documents = load_websites()
    all_documents.extend(website_documents)
    save_scraped_websites(website_documents)

    if not all_documents:
        print("\nNo documents found. Please add PDF or TXT files to the docs folder.")
        return False
    
    print(f"\nTotal documents to process: {len(all_documents)}")
    
    # Step 3: Chunk documents
    print("\nStep 3: Chunking documents...")
    chunks = chunk_documents(all_documents)
    if not chunks:
        print("Failed to create chunks from documents.")
        return False
    
    # Step 4: Create vector store
    print("\nStep 4: Creating vector store...")
    vector_store = create_vector_store(chunks)
    if not vector_store:
        print("Failed to create vector store.")
        return False
        
    # Step 5: Extract Key Facts
    print("\nStep 5: Extracting Key Facts...")
    extract_key_facts(all_documents)
    
    print("\n" + "=" * 60)
    print("INGESTION COMPLETE!")
    print(f"  - Text documents: {len(documents)}")
    if process_images:
        print(f"  - Image descriptions: {len(image_documents)}")
    print(f"  - Website pages: {len(website_documents)}")
    print(f"  - Total chunks: {len(chunks)}")
    print("=" * 60 + "\n")
    
    return True


if __name__ == "__main__":
    # Allow running this module directly for testing
    run_ingestion()
