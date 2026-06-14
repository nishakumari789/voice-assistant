"""
assistant/config.py
───────────────────
Central configuration for ARIA voice assistant.

HOW TO SET UP API KEYS:
────────────────────────
1. OpenWeatherMap (FREE):
   → https://openweathermap.org/api
   → Sign up → My API Keys → Copy key → paste below

2. NewsAPI (FREE):
   → https://newsapi.org/
   → Sign up → Get API Key → paste below

3. Anthropic Claude (FREE TIER):
   → https://console.anthropic.com/
   → Sign up → API Keys → Create Key → paste below
   → Used for answering general questions intelligently

SECURITY NOTE:
   Never commit your real API keys to GitHub.
   Consider using environment variables for production:
       import os
       OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_KEY", "")
"""

# ─── Weather ──────────────────────────────────────────────────────────────────
OPENWEATHER_API_KEY = " "  # ← Paste your key here
DEFAULT_CITY        = " "                   # ← Change to your city

# ─── News ─────────────────────────────────────────────────────────────────────
NEWS_API_KEY = " "              # ← Paste your key here

# ─── LLM (anthropic api keys) ─────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = " "
   # ← Paste your key here



# ─── General Settings ────────────────────────────────────────────────────────
DEBUG_MODE   = True     # Set False to hide log messages in production
LANGUAGE     = "en-IN"  # STT language code: "en-US" | "en-IN" | "hi-IN" etc.
WAKE_WORD    = "nova"   # The wake word (lowercase)