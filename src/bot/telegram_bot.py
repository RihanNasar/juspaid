"""
Telegram Bot Module for Juspaid Real Estate.
Handles all Telegram bot interactions and message processing.
"""

import logging
import html
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ParseMode

from src.core.config import settings
from src.services.rag_service import generate_response, check_vector_store_status
from src.services.audio_processor import process_voice_message, process_audio_message
from src.services.memory_service import clear_memory, get_memory

# Set up logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def escape_html(text: str) -> str:
    """Escape HTML special characters for Telegram HTML mode."""
    return html.escape(text)


def format_response(text: str) -> str:
    """
    Format response text for Telegram.
    Converts basic formatting to HTML and ensures proper display.
    """
    # Replace markdown-style bold with HTML
    import re
    
    # Convert **bold** to <b>bold</b>
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    
    # Convert *italic* to <i>italic</i> (but not if part of **)
    text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', text)
    
    # Convert `code` to <code>code</code>
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    
    # Remove markdown headers (# ## ###) - just keep the text
    text = re.sub(r'^#{1,3}\s+', '', text, flags=re.MULTILINE)
    
    # Convert bullet points
    text = re.sub(r'^[-•]\s+', '• ', text, flags=re.MULTILINE)
    
    return text


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle the /start command.
    Sends a welcome message to the user with a contact request button.
    """
    user = update.effective_user
    welcome_message = f"""Hey {escape_html(user.first_name)}! 👋 Welcome to <b>Juspaid Real Estate</b>!

I'm here to help you explore <b>Sandalwood Cave Forest</b> - our premium eco-friendly project! 🌿🏡

<b>I can help you with:</b>
• Cave Cottage details & features
• Eco-tourism amenities & lifestyle
• Pricing & investment potential (Start at ₹95 Lakhs)
• Location & connectivity

<b>Quick Actions:</b>
Type your question or send a voice note! 🎤

👇 <b>Want a specialist to call you?</b>
Tap the button below to share your contact details securely. Our team will reach out with exclusive details."""

    # Create the contact request button
    contact_button = KeyboardButton("📞 Request Callback / Details", request_contact=True)
    reply_markup = ReplyKeyboardMarkup([[contact_button]], resize_keyboard=True, one_time_keyboard=False)
    
    await update.message.reply_text(
        welcome_message, 
        parse_mode=ParseMode.HTML,
        reply_markup=reply_markup
    )


async def contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle shared contact information.
    """
    user = update.effective_user
    contact = update.message.contact
    
    logger.info(f"Received contact: {contact.first_name} - {contact.phone_number}")
    
    # In a production app, you would save this to a CRM or database
    # For now, we'll confirm receipt to the user
    
    thank_you_msg = f"""Thanks {escape_html(contact.first_name)}! 🌟

We've received your number (<b>{contact.phone_number}</b>).
One of our Sandalwood Cave Forest specialists will call you shortly to answer all your questions personally.

In the meantime, feel free to ask me anything here!"""

    # Remove the keyboard after they share contact
    failed_markup = ReplyKeyboardRemove()
    
    await update.message.reply_text(
        thank_you_msg,
        parse_mode=ParseMode.HTML,
        reply_markup=failed_markup
    )


async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle the /clear command.
    Clears the user's conversation history.
    """
    user_id = update.effective_user.id
    clear_memory(user_id)
    
    await update.message.reply_text(
        "🔄 Conversation cleared! How can I help you with Sandalwood Cave Forest today?",
        parse_mode=ParseMode.HTML
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle the /status command.
    Shows the current system status.
    """
    user_id = update.effective_user.id
    
    # Check vector store status
    vs_status = check_vector_store_status()
    
    # Get conversation memory status
    memory = get_memory(user_id)
    msg_count = len(memory)
    
    status_icon = "✅" if vs_status["available"] else "⚠️"
    
    status_message = f"""📊 <b>System Status</b>

<b>Knowledge Base:</b>
{status_icon} {vs_status["message"]}

<b>Your Session:</b>
💬 Messages in memory: {msg_count}

<b>Juspaid Real Estate Bot</b>
🏡 Sandalwood Cave Forest Assistant"""
    
    await update.message.reply_text(status_message, parse_mode=ParseMode.HTML)


async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming text messages.
    Processes the text through the RAG pipeline.
    """
    user_id = update.effective_user.id
    user_message = update.message.text
    
    logger.info(f"Received text from user {user_id}: {user_message[:50]}...")
    
    # Show typing indicator
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )
    
    try:
        # Generate response using RAG
        response = generate_response(user_message, user_id)
        
        # Format and send the response
        formatted_response = format_response(response)
        
        try:
            await update.message.reply_text(formatted_response, parse_mode=ParseMode.HTML)
        except Exception:
            # If HTML parsing fails, send as plain text
            await update.message.reply_text(response)
        
    except Exception as e:
        logger.error(f"Error handling text message: {e}")
        await update.message.reply_text(
            "❌ Sorry, I encountered an error. Please try again or contact Juspaid Real Estate directly.",
            parse_mode=ParseMode.HTML
        )


async def handle_voice_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming voice messages.
    Transcribes the audio and processes through RAG.
    """
    user_id = update.effective_user.id
    message_id = update.message.message_id
    voice = update.message.voice
    
    logger.info(f"Received voice message from user {user_id}")
    
    # Show typing indicator
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )
    
    try:
        # Transcribe the voice message
        transcription = await process_voice_message(voice, context.bot, message_id)
        
        if not transcription:
            await update.message.reply_text(
                "❌ Sorry, I couldn't understand your voice message. Please try again or type your question.",
                parse_mode=ParseMode.HTML
            )
            return
        
        # Log the transcription (don't show to user)
        logger.info(f"Transcribed: {transcription[:100]}...")
        
        # Generate response using RAG
        response = generate_response(transcription, user_id)
        
        # Format and send the response
        formatted_response = format_response(response)
        
        try:
            await update.message.reply_text(formatted_response, parse_mode=ParseMode.HTML)
        except Exception:
            await update.message.reply_text(response)
        
    except Exception as e:
        logger.error(f"Error handling voice message: {e}")
        await update.message.reply_text(
            "❌ Sorry, I encountered an error. Please try again or contact Juspaid Real Estate directly.",
            parse_mode=ParseMode.HTML
        )


async def handle_audio_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming audio file messages.
    Transcribes the audio and processes through RAG.
    """
    user_id = update.effective_user.id
    message_id = update.message.message_id
    audio = update.message.audio
    
    logger.info(f"Received audio file from user {user_id}")
    
    # Show typing indicator
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )
    
    try:
        # Transcribe the audio message
        transcription = await process_audio_message(audio, context.bot, message_id)
        
        if not transcription:
            await update.message.reply_text(
                "❌ Sorry, I couldn't process your audio file. Please try a voice message or type your question.",
                parse_mode=ParseMode.HTML
            )
            return
        
        # Log the transcription (don't show to user)
        logger.info(f"Transcribed audio: {transcription[:100]}...")
        
        # Generate response using RAG
        response = generate_response(transcription, user_id)
        
        # Format and send the response
        formatted_response = format_response(response)
        
        try:
            await update.message.reply_text(formatted_response, parse_mode=ParseMode.HTML)
        except Exception:
            await update.message.reply_text(response)
        
    except Exception as e:
        logger.error(f"Error handling audio message: {e}")
        await update.message.reply_text(
            "❌ Sorry, I encountered an error. Please try again or contact Juspaid Real Estate directly.",
            parse_mode=ParseMode.HTML
        )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle errors in the bot.
    Logs the error and notifies the user.
    """
    logger.error(f"Update {update} caused error {context.error}")
    
    if update and update.effective_message:
        await update.effective_message.reply_text(
            "❌ An unexpected error occurred. Please try again or contact Juspaid Real Estate directly.",
            parse_mode=ParseMode.HTML
        )


def create_application() -> Application:
    """
    Create and configure the Telegram bot application.
    
    Returns:
        Configured Application instance
    """
    # Create the application
    application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("clear", clear_command))
    application.add_handler(CommandHandler("status", status_command))
    
    # Add contact handler
    application.add_handler(MessageHandler(filters.CONTACT, contact_handler))
    
    # Add message handlers
    # NOTE: Filters.TEXT & ~filters.COMMAND ensures text messages don't catch commands
    # We added the contact button, so we need to handle text but not contact if user types normally
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))
    application.add_handler(MessageHandler(filters.VOICE, handle_voice_message))
    application.add_handler(MessageHandler(filters.AUDIO, handle_audio_message))
    
    # Add error handler
    application.add_error_handler(error_handler)
    
    return application


def run_bot() -> None:
    """
    Start the Telegram bot.
    """
    logger.info("Starting Juspaid Real Estate Bot...")
    
    # Check vector store status
    vs_status = check_vector_store_status()
    if not vs_status["available"]:
        logger.warning(f"Vector store warning: {vs_status['message']}")
    else:
        logger.info(f"Vector store status: {vs_status['message']}")
    
    # Create and run the application
    application = create_application()
    
    logger.info("Bot is running. Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)
