"""
Audio Processing Module.
Handles downloading and transcribing audio/voice messages from Telegram.
"""

import os
from pathlib import Path
from typing import Optional
from openai import OpenAI

from src.core.config import settings


# Initialize OpenAI client
client = OpenAI(api_key=settings.OPENAI_API_KEY)


async def download_audio(file, bot, message_id: int) -> Optional[Path]:
    """
    Download an audio file from Telegram.
    
    Args:
        file: Telegram File object
        bot: Telegram Bot instance
        message_id: Message ID for unique filename
        
    Returns:
        Path to the downloaded file, or None if download failed
    """
    try:
        # Create unique filename using message ID
        file_path = Path(settings.TEMP_AUDIO_PATH) / f"audio_{message_id}.ogg"
        
        # Download the file
        await file.download_to_drive(str(file_path))
        
        print(f"Downloaded audio to: {file_path}")
        return file_path
    except Exception as e:
        print(f"Error downloading audio: {e}")
        return None


def transcribe_audio(audio_path: Path) -> Optional[str]:
    """
    Transcribe an audio file using OpenAI Whisper.
    Uses a prompt to guide transcription for Malayalam/Manglish content.
    
    Note: Whisper doesn't directly support Malayalam, so we use a prompt
    to help it understand the context and transcribe more accurately.
    The model will auto-detect the language.
    
    Args:
        audio_path: Path to the audio file
        
    Returns:
        Transcribed text, or None if transcription failed
    """
    try:
        with open(audio_path, "rb") as audio_file:
            # Use Whisper API for transcription
            # Don't specify language - let Whisper auto-detect
            # Use a helpful prompt to guide transcription
            transcript = client.audio.transcriptions.create(
                model=settings.OPENAI_WHISPER_MODEL,
                file=audio_file,
                response_format="text",
                prompt="This is a voice message about real estate, property, Sandalwood Cave Forest project. The speaker may use Malayalam, English, or a mix of both (Manglish). Common terms: property, plot, acre, price, location, amenities, investment."
            )
        
        print(f"Transcription: {transcript}")
        return transcript.strip()
    except Exception as e:
        print(f"Error transcribing audio: {e}")
        return None
    finally:
        # Clean up the temporary audio file
        try:
            if audio_path.exists():
                os.remove(audio_path)
                print(f"Cleaned up audio file: {audio_path}")
        except Exception as e:
            print(f"Error cleaning up audio file: {e}")


async def process_voice_message(voice, bot, message_id: int) -> Optional[str]:
    """
    Process a voice message from Telegram.
    Downloads and transcribes the voice message.
    
    Args:
        voice: Telegram Voice object
        bot: Telegram Bot instance
        message_id: Message ID
        
    Returns:
        Transcribed text, or None if processing failed
    """
    try:
        # Get the file from Telegram
        file = await bot.get_file(voice.file_id)
        
        # Download the audio
        audio_path = await download_audio(file, bot, message_id)
        if not audio_path:
            return None
        
        # Transcribe the audio
        transcription = transcribe_audio(audio_path)
        return transcription
    except Exception as e:
        print(f"Error processing voice message: {e}")
        return None


async def process_audio_message(audio, bot, message_id: int) -> Optional[str]:
    """
    Process an audio message (music file, etc.) from Telegram.
    Downloads and transcribes the audio.
    
    Args:
        audio: Telegram Audio object
        bot: Telegram Bot instance
        message_id: Message ID
        
    Returns:
        Transcribed text, or None if processing failed
    """
    try:
        # Get the file from Telegram
        file = await bot.get_file(audio.file_id)
        
        # Download the audio
        audio_path = await download_audio(file, bot, message_id)
        if not audio_path:
            return None
        
        # Transcribe the audio
        transcription = transcribe_audio(audio_path)
        return transcription
    except Exception as e:
        print(f"Error processing audio message: {e}")
        return None
