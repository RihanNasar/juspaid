"""
WhatsApp Bot Module for Juspaid Real Estate.
Handles all WhatsApp Business API interactions and message processing.
Uses FastAPI for webhook handling.
"""

import logging
from fastapi import FastAPI, Request, Query, HTTPException
from fastapi.responses import PlainTextResponse
import uvicorn
import httpx

from src.core.config import settings
from src.schemas.whatsapp_models import WebhookPayload
from src.services.rag_service import generate_response, check_vector_store_status
from src.services.whatsapp_audio import process_whatsapp_voice
from src.services.memory_service import clear_memory, get_memory

# Set up logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(title="Juspaid WhatsApp Bot", version="1.0.0")

# WhatsApp API base URL
WA_API_URL = f"https://graph.facebook.com/v18.0/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"

# Sales phone number for callback
SALES_PHONE = "18008904946"


async def send_whatsapp_message(to: str, text: str) -> bool:
    """
    Send a text message via WhatsApp Business API.
    """
    try:
        headers = {
            "Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text}
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(WA_API_URL, json=payload, headers=headers)
            response.raise_for_status()
        
        logger.info(f"Message sent successfully to {to}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending WhatsApp message: {e}")
        return False


async def send_interactive_message(to: str, body_text: str, buttons: list) -> bool:
    """
    Send an interactive message with buttons via WhatsApp Business API.
    
    Args:
        to: Recipient phone number
        body_text: Main message body
        buttons: List of button dicts with 'id' and 'title' keys
    """
    try:
        headers = {
            "Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        button_rows = [{"type": "reply", "reply": {"id": btn["id"], "title": btn["title"]}} for btn in buttons]
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body_text},
                "action": {
                    "buttons": button_rows
                }
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(WA_API_URL, json=payload, headers=headers)
            response.raise_for_status()
        
        logger.info(f"Interactive message sent successfully to {to}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending interactive WhatsApp message: {e}")
        # Fallback to regular text message
        return await send_whatsapp_message(to, body_text)


async def send_welcome_message(to: str, name: str) -> None:
    """
    Send a welcome message with callback button to a new user.
    """
    welcome_text = f"""Hey {name}! 👋 Welcome to *Juspaid Real Estate*!

I'm Sara, your personal property advisor! 🌟 Super excited to help you explore *Sandalwood Cave Forest* – Kerala's most unique eco-investment opportunity! 🌿🏡

✨ *What makes this SO special:*
• Premium Cave Cottages starting at just ₹95 Lakhs
• 16 Sandalwood trees per unit → projected ₹4 Crore returns! 💰
• Stunning Wayanad location with eco-tourism income
• Your own slice of paradise in God's Own Country!

Just type your question or send a voice note! 🎤"""

    buttons = [
        {"id": "callback_request", "title": "📞 Request Callback"},
        {"id": "view_pricing", "title": "💰 View Pricing"}
    ]
    
    await send_interactive_message(to, welcome_text, buttons)


async def send_response_with_callback(to: str, response_text: str) -> None:
    """
    Send a response message with a callback button option.
    """
    buttons = [
        {"id": "callback_request", "title": "📞 Talk to Expert"}
    ]
    
    await send_interactive_message(to, response_text, buttons)


async def handle_button_response(sender: str, button_id: str) -> None:
    """
    Handle button click responses.
    """
    if button_id == "callback_request":
        callback_msg = f"""📞 *Fantastic choice!* 

One of our Sandalwood Cave Forest specialists will call you very soon – they're super excited to share more about this incredible opportunity!

🕐 *Business Hours:* 10 AM - 7 PM IST

Can't wait? Call us directly: *1800 890 4946* (Toll Free!)

You're going to LOVE what we have in store for you! 🌟"""
        
        await send_whatsapp_message(sender, callback_msg)
        
    elif button_id == "view_pricing":
        pricing_msg = """💰 *Sandalwood Cave Forest – Investment Overview*

🏡 *Cave Cottage Price:* ₹95 Lakhs (Special Offer!)
   Base value: ₹85 Lakhs

🌳 *Sandalwood Returns (16 trees):*
   • Per tree value at maturity: ₹25 Lakhs
   • Total projected return: *₹4 Crore!*
   • Timeline: 10-15 years

🏨 *Rental Income Potential:*
   • Nightly rate: ₹20,000 - ₹50,000
   • ~15 days occupancy/month
   • Projected: ₹3.75 Lakhs/month gross!

This is truly a once-in-a-lifetime opportunity! 🌟

Want to know more? Just ask away!"""
        
        buttons = [{"id": "callback_request", "title": "📞 Request Callback"}]
        await send_interactive_message(sender, pricing_msg, buttons)


async def handle_text_message(sender: str, message_text: str, message_id: str) -> None:
    """
    Handle incoming text messages.
    Processes the text through the RAG pipeline.
    """
    # Use WhatsApp-prefixed user ID for memory
    user_id = f"wa_{sender}"
    
    logger.info(f"Received text from {sender}: {message_text[:50]}...")
    
    # Check for special commands
    lower_text = message_text.lower().strip()
    
    if lower_text in ["start", "hi", "hello", "hey"]:
        await send_welcome_message(sender, "there")
        return
    
    if lower_text == "clear":
        clear_memory(user_id)
        await send_whatsapp_message(
            sender,
            "🔄 Conversation cleared! Ready to chat about Sandalwood Cave Forest? Ask me anything! 🌟"
        )
        return
    
    if lower_text in ["callback", "call", "call me"]:
        await handle_button_response(sender, "callback_request")
        return
    
    if lower_text in ["price", "pricing", "cost", "investment"]:
        await handle_button_response(sender, "view_pricing")
        return
    
    if lower_text == "status":
        vs_status = check_vector_store_status()
        memory = get_memory(user_id)
        msg_count = len(memory)
        
        status_icon = "✅" if vs_status["available"] else "⚠️"
        status_message = f"""📊 *System Status*

*Knowledge Base:*
{status_icon} {vs_status["message"]}

*Your Session:*
💬 Messages in memory: {msg_count}

*Juspaid Real Estate Bot*
🏡 Sandalwood Cave Forest Assistant"""
        
        await send_whatsapp_message(sender, status_message)
        return
    
    try:
        # Generate response using RAG
        response = generate_response(message_text, user_id)
        
        # Send the response with callback button
        await send_response_with_callback(sender, response)
        
    except Exception as e:
        logger.error(f"Error handling text message: {e}")
        await send_whatsapp_message(
            sender,
            "Oops! Let me connect you with our amazing sales team – they'll have all the answers! Call us at *1800 890 4946* 📞"
        )


async def handle_audio_message(sender: str, media_id: str, message_id: str) -> None:
    """
    Handle incoming audio/voice messages.
    Transcribes the audio and processes through RAG.
    """
    user_id = f"wa_{sender}"
    
    logger.info(f"Received audio message from {sender}")
    
    try:
        # Transcribe the voice message
        transcription = process_whatsapp_voice(media_id, message_id)
        
        if not transcription:
            await send_whatsapp_message(
                sender,
                "I couldn't quite catch that! 🎤 Mind sending another voice note or typing your question? I'm all ears! 👂"
            )
            return
        
        # Log the transcription
        logger.info(f"Transcribed: {transcription[:100]}...")
        
        # Generate response using RAG
        response = generate_response(transcription, user_id)
        
        # Send the response with callback button
        await send_response_with_callback(sender, response)
        
    except Exception as e:
        logger.error(f"Error handling audio message: {e}")
        await send_whatsapp_message(
            sender,
            "Oops! Let me connect you with our amazing sales team – they'll have all the answers! Call us at *1800 890 4946* 📞"
        )


@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge")
):
    """
    Verify the webhook endpoint for WhatsApp.
    """
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("Webhook verified successfully!")
        return PlainTextResponse(content=hub_challenge)
    else:
        logger.warning(f"Webhook verification failed. Token: {hub_verify_token}")
        raise HTTPException(status_code=403, detail="Forbidden")


@app.post("/webhook")
async def handle_webhook(payload: WebhookPayload):
    """
    Handle incoming webhook events from WhatsApp using Pydantic validation.
    """
    try:
        for entry in payload.entry:
            for change in entry.changes:
                if change.field == "messages" and change.value.messages:
                    for message in change.value.messages:
                        sender = message.from_
                        message_id = message.id
                        message_type = message.type
                        
                        if message_type == "text" and message.text:
                            await handle_text_message(sender, message.text.body, message_id)
                            
                        elif message_type in ["audio", "voice"] and (message.audio or message.voice):
                            media_id = message.audio.id if message.audio else message.voice.id
                            await handle_audio_message(sender, media_id, message_id)
                            
                        elif message_type == "interactive" and message.interactive:
                            if message.interactive.type == "button_reply" and message.interactive.button_reply:
                                await handle_button_response(sender, message.interactive.button_reply.id)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"Error handling webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    vs_status = check_vector_store_status()
    return {
        "status": "healthy",
        "vector_store": vs_status
    }


def run_whatsapp_bot():
    """
    Start the WhatsApp bot webhook server.
    """
    # Validate WhatsApp configuration
    if not settings.WHATSAPP_PHONE_NUMBER_ID or not settings.WHATSAPP_ACCESS_TOKEN:
        raise ValueError(
            "WhatsApp credentials not configured. "
            "Please set settings.WHATSAPP_PHONE_NUMBER_ID and settings.WHATSAPP_ACCESS_TOKEN in .env"
        )
    
    logger.info("Starting Juspaid WhatsApp Bot...")
    
    # Check vector store status
    vs_status = check_vector_store_status()
    if not vs_status["available"]:
        logger.warning(f"Vector store warning: {vs_status['message']}")
    else:
        logger.info(f"Vector store status: {vs_status['message']}")
    
    logger.info(f"Webhook server running on port {settings.WHATSAPP_WEBHOOK_PORT}")
    logger.info("Make sure to expose this port with ngrok or similar for WhatsApp webhooks.")
    
    # Run FastAPI app with uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.WHATSAPP_WEBHOOK_PORT)
