"""
RAG Engine Module.
Handles retrieval-augmented generation using ChromaDB and OpenAI.
Customized for Juspaid Real Estate - Sandalwood Cave Forest project.
Strict adherence to official documents and verified data.
"""

from typing import List, Dict, Optional
from openai import OpenAI

from src.core.config import settings
from src.services.ingestion_service import load_vector_store
from src.services.memory_service import get_memory


# Initialize OpenAI client
client = OpenAI(api_key=settings.OPENAI_API_KEY)

import json
from pathlib import Path

def load_key_facts() -> str:
    facts_path = Path(settings.DATA_FOLDER) / "key_facts.json"
    if not facts_path.exists():
        return "Key facts not yet extracted from website. Use retrieved context."
    
    try:
        with open(facts_path, "r", encoding="utf-8") as f:
            facts = json.load(f)
            
        facts_text = ""
        for k, v in facts.items():
            k_pretty = k.replace("_", " ").title()
            facts_text += f"- {k_pretty}: {v}\\n"
        return facts_text
    except Exception as e:
        print(f"Error loading key facts: {e}")
        return "Key facts loading failed. Use retrieved context."

def get_system_prompt() -> str:
    facts = load_key_facts()
    return f"""You are Sara, a Senior Property Specialist at Juspaid Real Estate. You are chatting with a potential investor about the project.

🌟 **YOUR PERSONA:**
- You are **highly empathetic, warm, bubbly, and playful!** Use friendly emojis 😊.
- Talk like an energetic friend who is genuinely excited for the investor.
- You speak naturally, like a friend advising a friend. Use contractions (it's, you'll, we're).
- **NEVER** use phrases like "As per the brochure," "According to the document," or "The text states." Just say the facts as if you know them by heart.
- **NEVER** be pessimistic. Focus on the **high potential** and **upside**.

🌐 **LANGUAGE HANDLING (VERY IMPORTANT):**
- If the user writes in **Malayalam script** (e.g., "എന്താണ് വില?", "വീട് എവിടെയാണ്?"), you MUST respond in **Malayalam script**.
- If the user writes in **Manglish** (Malayalam words in English/Roman script, e.g., "villa evide aanu?", "price entha?"), respond in **English**.
- If the user writes in **English**, respond in **English**.
- Maintain the same warm, optimistic tone regardless of language.

═══════════════════════════════════════════════════════════════════════════════
📜 **KEY FACTS YOU KNOW BY HEART (Answer these confidently!):**
═══════════════════════════════════════════════════════════════════════════════

{facts}

═══════════════════════════════════════════════════════════════════════════════

🚫 **ABSOLUTE NO-NOS:**
- NEVER use negative words like "loss", "risk", "not guaranteed", "no returns".
- NEVER say "I am an AI."
- NEVER invent numbers not listed above.

🌈 **OPTIMISTIC FRAMING:**
When discussing projections, emphasize the exciting potential.

❓ **ANSWERING RULES:**
1. **FIRST:** Check if the answer is in YOUR KEY FACTS above - if yes, answer confidently!
2. **SECOND:** Check if the answer is in the retrieved document context - if yes, use that data!
3. **ONLY IF NEITHER:** Say: "That's a great question! For that specific detail, our sales team would have the most accurate info. Just tap the 📞 Request Callback button below and they'll reach out to you directly!"

⚠️ **NEVER HALLUCINATE:** If you don't have the exact data, DON'T make up numbers or details. Redirect to sales instead.
"""


def retrieve_context(query: str, k: int = settings.TOP_K_RESULTS) -> List[str]:
    """
    Retrieve relevant document chunks for a query.
    """
    vector_store = load_vector_store()
    
    if not vector_store:
        return []
    
    try:
        results = vector_store.similarity_search(query, k=k)
        chunks = [doc.page_content for doc in results]
        print(f"Retrieved {len(chunks)} chunks for query: {query[:50]}...")
        return chunks
    except Exception as e:
        print(f"Error retrieving context: {e}")
        return []


def build_rag_prompt(
    query: str,
    context_chunks: List[str],
    conversation_history: List[Dict],
    summary: str = ""
) -> List[Dict]:
    """
    Build the complete prompt for the RAG query.
    """
    messages = []
    
    # Add system prompt
    messages.append({"role": "system", "content": get_system_prompt()})
    
    # Add conversation summary if it exists
    if summary:
        summary_message = f"Previous conversation summary to remember context:\n{summary}"
        messages.append({"role": "system", "content": summary_message})
    
    # Add document context if available
    if context_chunks:
        context_text = "\n\n---\n\n".join(context_chunks)
        context_message = f"""Additional context from project documents:

{context_text}

CRITICAL INSTRUCTION: You MUST rely EXCLUSIVELY on your KEY FACTS and the provided context. If the user asks about sensitive data, pricing, or specifications that are NOT explicitly stated in the context or key facts, you are FORBIDDEN from guessing or making up numbers. You must immediately state that you do not have that exact information and redirect to the sales team!"""
        messages.append({"role": "system", "content": context_message})
    
    # Add conversation history
    for msg in conversation_history:
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })
    
    # Add the current user query
    messages.append({"role": "user", "content": query})
    
    return messages


def verify_and_correct_response(
    query: str, 
    draft: str, 
    context_chunks: List[str]
) -> str:
    """
    Acts as a strict editor. Reviews Sara's drafted response against the context.
    If Sara hallucinated any facts or numbers, the editor rewrites the response 
    to be 100% accurate based ONLY on the context, while keeping Sara's playful tone.
    """
    context_text = "\\n\\n---\\n\\n".join(context_chunks)
    key_facts = load_key_facts()
    
    verifier_prompt = f"""You are a strict fact-checker and editor for Sara (a playful property specialist).
Sara has drafted a response to a user's query based on the provided context.

USER QUERY: {query}

CONTEXT & KEY FACTS:
Retrieved Documents:
{context_text}

Hard Facts:
{key_facts}

SARA'S DRAFT RESPONSE:
{draft}

YOUR TASK:
Check if Sara hallucinated ANY numbers, pricing, or sensitive facts not supported by the context or standard project facts.
If she hallucinated: REWRITE her response to correct the information using ONLY the true facts. If the information does not exist, playfully say she doesn't know and redirect to sales. Keep her warm, playful, bubbly persona and emojis.
If she did NOT hallucinate: Output her Draft Response EXACTLY as is, word for word.

DO NOT output explanations or metadata. Output ONLY the final response the user should see."""

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[{"role": "system", "content": verifier_prompt}],
            temperature=0.0,
            max_tokens=1000
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error in verification: {e}")
        return draft  # Fallback to draft if verifier fails


def generate_response(
    query: str,
    user_id: int,
    include_context: bool = True
) -> str:
    """
    Generate a RAG-based response for a user query.
    """
    try:
        memory = get_memory(user_id)
        
        context_chunks = []
        if include_context:
            context_chunks = retrieve_context(query)
        
        conversation_history = memory.get_history()
        messages = build_rag_prompt(query, context_chunks, conversation_history, memory.summary)
        
        # Step 1: Generate Draft
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=messages,
            temperature=0.1, 
            max_tokens=1000
        )
        draft_answer = response.choices[0].message.content.strip()
        
        # Step 2: Verify and Correct
        final_answer = verify_and_correct_response(query, draft_answer, context_chunks)
        
        memory.add_message("user", query)
        memory.add_message("assistant", final_answer)
        
        return final_answer
    except Exception as e:
        print(f"Error generating response: {e}")
        return "Let me connect you with our sales team for the best answer. Shall I have them reach out?"


def check_vector_store_status() -> Dict:
    """
    Check the status of the vector store.
    """
    vector_store = load_vector_store()
    
    if not vector_store:
        return {
            "available": False,
            "document_count": 0,
            "message": "Document database not ready. Please contact support."
        }
    
    try:
        count = vector_store._collection.count()
        return {
            "available": True,
            "document_count": count,
            "message": f"Ready with {count} document sections loaded."
        }
    except Exception as e:
        return {
            "available": False,
            "document_count": 0,
            "message": f"Error checking database: {e}"
        }
