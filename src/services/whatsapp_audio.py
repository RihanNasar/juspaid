"""
WhatsApp Audio Processing Module.
Handles downloading and transcribing audio/voice messages from WhatsApp.
"""

import os
import httpx
from pathlib import Path
from typing import Optional
from openai import OpenAI

from src.core.config import settings


# Initialize OpenAI client
client = OpenAI(api_key=settings.OPENAI_API_KEY)


def download_whatsapp_audio(media_id: str, message_id: str) -> Optional[Path]:
    """
    Download an audio file from WhatsApp using the Media API.
    
    Args:
        media_id: WhatsApp media ID
        message_id: Message ID for unique filename
        
    Returns:
        Path to the downloaded file, or None if download failed
    """
    try:
        # Step 1: Get the media URL
        media_url_endpoint = f"https://graph.facebook.com/v18.0/{media_id}"
        headers = {"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}"}
        
        with httpx.Client() as http_client:
            response = http_client.get(media_url_endpoint, headers=headers)
            response.raise_for_status()
            
            media_data = response.json()
            download_url = media_data.get("url")
            
            if not download_url:
                print(f"No download URL found for media {media_id}")
                return None
            
            # Step 2: Download the actual audio file
            audio_response = http_client.get(download_url, headers=headers)
            audio_response.raise_for_status()
        
        # Create unique filename using message ID
        file_path = Path(settings.TEMP_AUDIO_PATH) / f"wa_audio_{message_id}.ogg"
        
        with open(file_path, "wb") as f:
            f.write(audio_response.content)
        
        print(f"Downloaded WhatsApp audio to: {file_path}")
        return file_path
        
    except Exception as e:
        print(f"Error downloading WhatsApp audio: {e}")
        return None


def transcribe_whatsapp_audio(audio_path: Path) -> Optional[str]:
    """
    Transcribe an audio file using OpenAI Whisper.
    Supports Malayalam and Manglish content.
    
    Args:
        audio_path: Path to the audio file
        
    Returns:
        Transcribed text, or None if transcription failed
    """
    try:
        with open(audio_path, "rb") as audio_file:
            # Use Whisper API for transcription
            # Let Whisper auto-detect the language (supports Malayalam)
            transcript = client.audio.transcriptions.create(
                model=settings.OPENAI_WHISPER_MODEL,
                file=audio_file,
                response_format="text",
                prompt="This is a voice message about real estate, property, Sandalwood Cave Forest project. The speaker may use Malayalam, English, or a mix of both (Manglish). Common terms: property, plot, acre, price, location, amenities, investment, villa, cottage."
            )
        
        print(f"WhatsApp Transcription: {transcript}")
        return transcript.strip()
        
    except Exception as e:
        print(f"Error transcribing WhatsApp audio: {e}")
        return None
        
    finally:
        # Clean up the temporary audio file
        try:
            if audio_path.exists():
                os.remove(audio_path)
                print(f"Cleaned up audio file: {audio_path}")
        except Exception as e:
            print(f"Error cleaning up audio file: {e}")


def process_whatsapp_voice(media_id: str, message_id: str) -> Optional[str]:
    """
    Process a voice message from WhatsApp.
    Downloads and transcribes the voice message.
    
    Args:
        media_id: WhatsApp media ID
        message_id: Message ID
        
    Returns:
        Transcribed text, or None if processing failed
    """
    try:
        # Download the audio
        audio_path = download_whatsapp_audio(media_id, message_id)
        if not audio_path:
            return None
        
        # Transcribe the audio
        transcription = transcribe_whatsapp_audio(audio_path)
        return transcription
        
    except Exception as e:
        print(f"Error processing WhatsApp voice message: {e}")
        return None
