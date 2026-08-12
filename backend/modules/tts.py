import os
import tempfile
import pyttsx3
from gtts import gTTS
import io

def speak_offline(text: str) -> bytes:
    """
    Uses pyttsx3 to generate speech locally.
    Saves to a temporary WAV file, reads bytes, and deletes the file.
    """
    engine = pyttsx3.init()
    
    # Create a temporary file
    fd, temp_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    
    try:
        engine.save_to_file(text, temp_path)
        engine.runAndWait()
        
        with open(temp_path, "rb") as f:
            audio_bytes = f.read()
            
        return audio_bytes
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def speak_online(text: str) -> bytes:
    """
    Uses Google Text-to-Speech (gTTS) to generate speech via cloud API.
    Returns MP3 audio bytes.
    """
    tts = gTTS(text=text, lang='en')
    fp = io.BytesIO()
    tts.write_to_fp(fp)
    fp.seek(0)
    return fp.read()

def speak(text: str, prefer_offline: bool = True) -> tuple[bytes, str]:
    """
    Tries speak_offline first if prefer_offline is True.
    If it fails or prefer_offline is False, falls back to speak_online.
    Returns a tuple of (audio_bytes, content_type).
    """
    if prefer_offline:
        try:
            audio_bytes = speak_offline(text)
            return audio_bytes, "audio/wav"
        except Exception as e:
            print(f"Offline TTS failed: {e}. Falling back to online TTS.")
            
    # Fallback or online preferred
    audio_bytes = speak_online(text)
    return audio_bytes, "audio/mpeg"
