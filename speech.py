"""
assistant/speech.py
───────────────────
Handles all voice I/O for ARIA:
  • listen()  – microphone → text  (using SpeechRecognition + Google STT)
  • speak()   – text → voice       (using pyttsx3, fully offline)
"""

import speech_recognition as sr
import pyttsx3
import threading
from assistant.utils import log

# ─── TTS Engine Setup ──────────────────────────────────────────────────────────
# pyttsx3 is initialized once and reused (creating it each time is slow)
_tts_engine = None
_tts_lock = threading.Lock()  # Prevent concurrent speech calls


def _get_tts_engine():
    """
    Lazily initializes and returns the TTS engine.
    Using a singleton pattern so we don't recreate the engine every call.
    """
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = pyttsx3.init()

        # ── Voice Settings ──────────────────────────────────────────────────
        _tts_engine.setProperty("rate", 175)     # Speed: words per minute (150-200 is natural)
        _tts_engine.setProperty("volume", 0.95)  # Volume: 0.0 to 1.0

        # Try to pick a natural-sounding voice
        voices = _tts_engine.getProperty("voices")
        if voices:
            # Prefer female voice (index 1) if available, else use first voice
            preferred_index = 1 if len(voices) > 1 else 0
            _tts_engine.setProperty("voice", voices[preferred_index].id)

    return _tts_engine


def speak(text: str):
    """
    Convert text to speech and play it through speakers.

    Args:
        text (str): The text to speak aloud.

    Example:
        speak("Hello! How can I help you?")
    """
    if not text or not text.strip():
        return  # Nothing to say

    # Print what the assistant is saying (for debugging / visual feedback)
    print(f"\n  🤖 NOVA: {text}\n")
    log(f"Speaking: {text}")

    with _tts_lock:
        try:
            engine = _get_tts_engine()
            engine.say(text)
            engine.runAndWait()
        except RuntimeError as e:
            # Engine sometimes throws if called while already running
            log(f"TTS RuntimeError (safe to ignore): {e}")
        except Exception as e:
            log(f"TTS Error: {e}")
            print(f"  [TTS failed, text was: {text}]")


def listen(
    timeout: int = 5,
    phrase_limit: int = 10,
    prompt: str = "  🎙️  Listening...",
    language: str = "en-US"
) -> str | None:
    """
    Listen via microphone and convert speech to text.

    Args:
        timeout      (int): Seconds to wait for speech to start.
        phrase_limit (int): Max seconds for the spoken phrase.
        prompt       (str): Message printed before listening (set "" to silence).
        language     (str): BCP-47 language tag, e.g. "en-US", "en-IN", "hi-IN".

    Returns:
        str | None: Recognized text (lowercase, stripped), or None on failure.

    Example:
        command = listen(timeout=5, phrase_limit=8)
        if command:
            print("You said:", command)
    """
    recognizer = sr.Recognizer()

    # ── Microphone Sensitivity Tuning ───────────────────────────────────────
    # energy_threshold: how loud a sound must be to count as speech
    # dynamic_energy_threshold: auto-adjust for ambient noise
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8   # Seconds of silence = end of phrase

    if prompt:
        print(prompt)

    try:
        # ── Open Microphone ─────────────────────────────────────────────────
        with sr.Microphone() as source:
            # Adjust for ambient noise (short calibration each listen)
            recognizer.adjust_for_ambient_noise(source, duration=0.5)

            try:
                # Record audio from microphone
                audio = recognizer.listen(
                    source,
                    timeout=timeout,        # Wait up to N seconds for speech to start
                    phrase_time_limit=phrase_limit  # Max N seconds of speech
                )
            except sr.WaitTimeoutError:
                # No speech detected within the timeout window
                log("Listen timeout - no speech detected.")
                return None

        # ── Speech-to-Text via Google Web Speech API (free) ─────────────────
        text = recognizer.recognize_google(audio, language=language)
        text = text.strip().lower()

        print(f"  👤 Nisha: {text}")
        log(f"Heard: '{text}'")
        return text

    # ── Error Handling ───────────────────────────────────────────────────────
    except sr.UnknownValueError:
        # Audio was heard but couldn't be understood
        log("Speech not understood.")
        return None

    except sr.RequestError as e:
        # Google STT API call failed (no internet, quota exceeded, etc.)
        log(f"Google STT API error: {e}")
        print("  ⚠️  Could not reach speech service. Check your internet connection.")
        return None

    except OSError as e:
        # Microphone not found or permission denied
        log(f"Microphone error: {e}")
        print("  ❌ Microphone not accessible. Check connections and permissions.")
        return None

    except Exception as e:
        log(f"Unexpected listen error: {e}")
        return None