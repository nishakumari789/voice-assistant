"""
assistant/handlers.py
─────────────────────
All handler functions for NOVA voice assistant.
Each function corresponds to one type of user command and returns a string
(the spoken response). Handlers are kept independent so they're easy to test
and extend.

Sections:
    A. Greetings & Identity
    B. Time & Date
    C. Weather (OpenWeatherMap API)
    D. Web – Search, YouTube, Open Site
    E. App Launcher (Windows / macOS / Linux)
    F. Wikipedia / Knowledge
    G. News (NewsAPI)
    H. Math Calculator
    I. Jokes
    J. Suggestions / Ideas
    K. System Control
    L. Reminders
    M. LLM Fallback (Anthropic Claude API)
"""

import os
import re
import random
import webbrowser
import subprocess
import datetime
import math

import requests

from assistant.utils import log
from assistant.config import (
    OPENWEATHER_API_KEY,
    NEWS_API_KEY,
    ANTHROPIC_API_KEY,

    DEFAULT_CITY,
)


# ══════════════════════════════════════════════════════════════════════════════
# A. GREETINGS & IDENTITY
# ══════════════════════════════════════════════════════════════════════════════

def greet() -> str:
    """Return a time-appropriate greeting."""
    hour = datetime.datetime.now().hour

    if 5 <= hour < 12:
        period = "Good morning"
    elif 12 <= hour < 17:
        period = "Good afternoon"
    elif 17 <= hour < 21:
        period = "Good evening"
    else:
        period = "Good night"

    responses = [
        f"{period}! How can I assist you today?",
        f"{period}! What can I do for you?",
        "Hello! I'm here and ready to help.",
        "Hey there! What do you need?",
    ]
    return random.choice(responses)


def identity() -> str:
    """Describe what NOVA can do."""
    return (
        "I'm Nova, your AI voice assistant. "
        "I can tell you the time and date, check the weather, "
        "search the web, open applications, answer general questions, "
        "tell jokes, and much more. Just ask!"
    )


# ══════════════════════════════════════════════════════════════════════════════
# B. TIME & DATE
# ══════════════════════════════════════════════════════════════════════════════

def get_time() -> str:
    """Return the current local time."""
    now = datetime.datetime.now()
    # Format: "3:45 PM"
    time_str = now.strftime("%I:%M %p")
    return f"The current time is {time_str}."


def get_date() -> str:
    """Return today's date in a natural format."""
    today = datetime.datetime.now()
    # Format: "Sunday, April 19, 2026"
    date_str = today.strftime("%A, %B %d, %Y")
    return f"Today is {date_str}."


# ══════════════════════════════════════════════════════════════════════════════
# C. WEATHER
# ══════════════════════════════════════════════════════════════════════════════

def get_weather(city: str = "") -> str:
    """
    Fetch current weather for a city using OpenWeatherMap API.
    Falls back to DEFAULT_CITY from config if no city is given.

    Requires: OPENWEATHER_API_KEY in config.py
    Free tier: https://openweathermap.org/api
    """
    city = city.strip() or DEFAULT_CITY

    if not OPENWEATHER_API_KEY or OPENWEATHER_API_KEY == "YOUR_OPENWEATHER_KEY":
        return (
            f"I'd love to check the weather in {city}, but the OpenWeatherMap API key "
            "is not configured. Add your free key in assistant/config.py."
        )

    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": city,
            "appid": OPENWEATHER_API_KEY,
            "units": "metric",   # Change to "imperial" for Fahrenheit
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if data.get("cod") != 200:
            return f"Sorry, I couldn't find weather data for {city}."

        # Parse response fields
        description = data["weather"][0]["description"].capitalize()
        temp        = data["main"]["temp"]
        feels_like  = data["main"]["feels_like"]
        humidity    = data["main"]["humidity"]
        city_name   = data["name"]
        country     = data["sys"]["country"]

        return (
            f"Weather in {city_name}, {country}: {description}. "
            f"Temperature is {temp:.1f}°C, feels like {feels_like:.1f}°C. "
            f"Humidity is {humidity}%."
        )

    except requests.exceptions.ConnectionError:
        return "I can't reach the weather service. Please check your internet connection."
    except Exception as e:
        log(f"Weather error: {e}")
        return "I ran into an issue fetching the weather. Please try again."


# ══════════════════════════════════════════════════════════════════════════════
# D. WEB – SEARCH, YOUTUBE, OPEN SITE
# ══════════════════════════════════════════════════════════════════════════════

# Map of common spoken site names → their URLs
KNOWN_SITES = {
    "google":         "https://www.google.com",
    "youtube":        "https://www.youtube.com",
    "facebook":       "https://www.facebook.com",
    "twitter":        "https://www.twitter.com",
    "instagram":      "https://www.instagram.com",
    "github":         "https://www.github.com",
    "stackoverflow":  "https://stackoverflow.com",
    "wikipedia":      "https://www.wikipedia.org",
    "gmail":          "https://mail.google.com",
    "reddit":         "https://www.reddit.com",
    "linkedin":       "https://www.linkedin.com",
    "amazon":         "https://www.amazon.in",
    "flipkart":       "https://www.flipkart.com",
    "netflix":        "https://www.netflix.com",
}


def google_search(query: str) -> str:
    """Open a Google search for the query in the default browser."""
    if not query:
        return "What would you like me to search for?"

    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    log(f"Opened Google search: {query}")
    return f"Searching Google for: {query}"


def open_youtube(query: str = "") -> str:
    """Open YouTube, optionally with a search query."""
    if query:
        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"Opening YouTube search for: {query}"
    else:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube."


def open_website(site: str) -> str:
    """
    Open a website. Checks known-sites map first, then tries to construct a URL.
    """
    site = site.strip().lower()

    if not site:
        return "Which website would you like me to open?"

    # Check known sites map
    for name, url in KNOWN_SITES.items():
        if name in site:
            webbrowser.open(url)
            log(f"Opened known site: {url}")
            return f"Opening {name.capitalize()}."

    # If it looks like a domain already, open directly
    if "." in site:
        url = site if site.startswith("http") else f"https://{site}"
        webbrowser.open(url)
        return f"Opening {site}."

    # Otherwise, treat it as a Google search
    return google_search(site)


# ══════════════════════════════════════════════════════════════════════════════
# E. APPLICATION LAUNCHER
# ══════════════════════════════════════════════════════════════════════════════

def open_application(app_name: str) -> str:
    """
    Open a desktop application by name.
    Works on Windows, macOS, and Linux.
    """
    import platform
    system = platform.system()
    app_name = app_name.strip().lower()

    if not app_name:
        return "Which application would you like me to open?"

    # ── Windows App Map ──────────────────────────────────────────────────────
    windows_apps = {
        "notepad":         "notepad.exe",
        "calculator":      "calc.exe",
        "chrome":          r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "firefox":         r"C:\Program Files\Mozilla Firefox\firefox.exe",
        "paint":           "mspaint.exe",
        "word":            "winword",
        "excel":           "excel",
        "powerpoint":      "powerpnt",
        "vs code":         "code",
        "vscode":          "code",
        "visual studio code": "code",
        "file explorer":   "explorer.exe",
        "explorer":        "explorer.exe",
        "task manager":    "taskmgr.exe",
        "command prompt":  "cmd.exe",
        "terminal":        "wt.exe",   # Windows Terminal
        "snipping tool":   "snippingtool.exe",
    }

    # ── macOS App Map ────────────────────────────────────────────────────────
    mac_apps = {
        "chrome":     "Google Chrome",
        "firefox":    "Firefox",
        "safari":     "Safari",
        "terminal":   "Terminal",
        "vs code":    "Visual Studio Code",
        "vscode":     "Visual Studio Code",
        "finder":     "Finder",
        "calculator": "Calculator",
        "notes":      "Notes",
        "mail":       "Mail",
    }

    # ── Linux App Map ────────────────────────────────────────────────────────
    linux_apps = {
        "chrome":        "google-chrome",
        "firefox":       "firefox",
        "terminal":      "gnome-terminal",
        "calculator":    "gnome-calculator",
        "vs code":       "code",
        "vscode":        "code",
        "file manager":  "nautilus",
        "notepad":       "gedit",
        "text editor":   "gedit",
    }

    try:
        if system == "Windows":
            cmd = windows_apps.get(app_name, app_name)
            os.startfile(cmd) if os.path.isabs(cmd) else subprocess.Popen(cmd, shell=True)

        elif system == "Darwin":  # macOS
            app = mac_apps.get(app_name, app_name.title())
            subprocess.Popen(["open", "-a", app])

        else:  # Linux
            cmd = linux_apps.get(app_name, app_name)
            subprocess.Popen([cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        log(f"Opened application: {app_name} on {system}")
        return f"Opening {app_name}."

    except FileNotFoundError:
        return f"I couldn't find {app_name} on your system."
    except Exception as e:
        log(f"App launch error: {e}")
        return f"I had trouble opening {app_name}. Make sure it's installed."


# ══════════════════════════════════════════════════════════════════════════════
# F. WIKIPEDIA / KNOWLEDGE
# ══════════════════════════════════════════════════════════════════════════════

def wikipedia_search(topic: str) -> str:
    """
    Fetch a short Wikipedia summary for a topic.
    Uses the free Wikipedia REST API (no key needed).
    """
    if not topic:
        return "What topic would you like me to look up?"

    try:
        # Wikipedia summary endpoint
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ', '_')}"
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            data = response.json()
            extract = data.get("extract", "")
            if extract:
                # Return first 2 sentences to keep it brief for voice
                sentences = extract.split(". ")
                summary = ". ".join(sentences[:2]) + "."
                return summary
            else:
                return f"I found a Wikipedia page for {topic} but it has no summary."

        elif response.status_code == 404:
            # Try a Google search instead
            return google_search(topic) or f"I couldn't find information on {topic}."
        else:
            return f"I had trouble looking up {topic}."

    except requests.exceptions.ConnectionError:
        return "I can't reach Wikipedia right now. Check your internet connection."
    except Exception as e:
        log(f"Wikipedia error: {e}")
        return f"I ran into an error looking up {topic}."


# ══════════════════════════════════════════════════════════════════════════════
# G. NEWS
# ══════════════════════════════════════════════════════════════════════════════

def get_news() -> str:
    """
    Fetch top 3 news headlines from NewsAPI.
    Free tier: https://newsapi.org/

    Requires: NEWS_API_KEY in config.py
    """
    if not NEWS_API_KEY or NEWS_API_KEY == "YOUR_NEWS_API_KEY":
        return (
            "News is not configured. Add your free NewsAPI key in assistant/config.py. "
            "You can get one at newsapi.org."
        )

    try:
        url = "https://newsapi.org/v2/top-headlines"
        params = {
            "country": "in",        # "in" = India, "us" = USA, etc.
            "pageSize": 3,
            "apiKey": NEWS_API_KEY,
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        articles = data.get("articles", [])
        if not articles:
            return "I couldn't find any news headlines right now."

        headlines = [a["title"] for a in articles if a.get("title")]
        result = "Here are the top headlines. "
        for i, h in enumerate(headlines, 1):
            result += f"Number {i}: {h}. "
        return result

    except requests.exceptions.ConnectionError:
        return "I can't reach the news service. Check your internet."
    except Exception as e:
        log(f"News error: {e}")
        return "I had trouble fetching the news."


# ══════════════════════════════════════════════════════════════════════════════
# H. MATH CALCULATOR
# ══════════════════════════════════════════════════════════════════════════════

def calculate(expression: str) -> str:
    """
    Evaluate a basic math expression safely.
    Supports: +, -, *, /, **, sqrt, %, parentheses.
    """
    if not expression:
        return ""

    # Clean spoken input: "two plus two" → not handled here (keep it simple)
    # We handle simple numeric expressions like "25 * 4" or "sqrt of 144"
    expr = expression.lower()
    expr = expr.replace("x", "*").replace("times", "*")
    expr = expr.replace("divided by", "/").replace("plus", "+").replace("minus", "-")
    expr = expr.replace("squared", "**2").replace("cubed", "**3")
    expr = re.sub(r"square root of (\d+)", r"math.sqrt(\1)", expr)
    expr = re.sub(r"sqrt of (\d+)", r"math.sqrt(\1)", expr)

    # Whitelist only safe characters before eval
    if re.search(r"[^0-9\s\+\-\*\/\(\)\.\%\^mathsqrt]", expr):
        return ""  # Unsafe expression - don't evaluate

    try:
        # Safely evaluate using a restricted namespace
        result = eval(expr, {"__builtins__": {}}, {"math": math})
        return f"The answer is {result}."
    except Exception:
        return ""  # Couldn't parse - let brain fall through to next handler


# ══════════════════════════════════════════════════════════════════════════════
# I. JOKES
# ══════════════════════════════════════════════════════════════════════════════

JOKES = [
    "Why don't scientists trust atoms? Because they make up everything!",
    "Why did the scarecrow win an award? Because he was outstanding in his field!",
    "I told my computer I needed a break. Now it won't stop sending me Kit Kat ads.",
    "Why do programmers prefer dark mode? Because light attracts bugs!",
    "What do you call a fish without eyes? A fsh!",
    "Why did the math book look so sad? Because it had too many problems.",
    "I would tell you a joke about UDP but you might not get it.",
    "A SQL query walks into a bar, walks up to two tables and asks: 'Can I join you?'",
    "Why do Java developers wear glasses? Because they don't C sharp!",
    "How many programmers does it take to change a light bulb? None. That's a hardware problem.",
]


def tell_joke() -> str:
    """Return a random joke."""
    return random.choice(JOKES)


# ══════════════════════════════════════════════════════════════════════════════
# J. SUGGESTIONS / IDEAS
# ══════════════════════════════════════════════════════════════════════════════

SUGGESTIONS = [
    "You could learn something new today. Try a free online course on Coursera or YouTube.",
    "How about going for a 20-minute walk? It clears your mind and boosts energy.",
    "This is a good time to read a book you've been putting off.",
    "Try a new recipe today. Cooking is a great creative outlet.",
    "Reach out to a friend or family member you haven't talked to in a while.",
    "Write in a journal for 10 minutes. It's surprisingly therapeutic.",
    "Listen to a new podcast on a topic you've always been curious about.",
    "Do a quick 10-minute meditation. There are great free apps like Insight Timer.",
    "Try drawing or doodling something. You don't need to be an artist to enjoy it.",
    "Set a small goal for today, just one thing, and accomplish it. You'll feel great.",
    "Declutter one small area of your room. A tidy space helps a tidy mind.",
    "Watch a TED talk. You'll likely learn something interesting in under 20 minutes.",
]


def suggest_idea() -> str:
    """Return a random activity suggestion."""
    return random.choice(SUGGESTIONS)


# ══════════════════════════════════════════════════════════════════════════════
# K. SYSTEM CONTROL
# ══════════════════════════════════════════════════════════════════════════════

def shutdown_system() -> str:
    """Initiate system shutdown (with 30-second delay for safety)."""
    import platform
    system = platform.system()

    try:
        if system == "Windows":
            os.system("shutdown /s /t 30")
        elif system == "Darwin":
            os.system("sudo shutdown -h +1")
        else:  # Linux
            os.system("shutdown -h +1")

        return "Your computer will shut down in 30 seconds. Say cancel shutdown to abort."
    except Exception as e:
        log(f"Shutdown error: {e}")
        return "I couldn't initiate shutdown. You may need administrator privileges."


def restart_system() -> str:
    """Initiate system restart."""
    import platform
    system = platform.system()

    try:
        if system == "Windows":
            os.system("shutdown /r /t 30")
        elif system == "Darwin":
            os.system("sudo shutdown -r +1")
        else:
            os.system("shutdown -r +1")

        return "Restarting your computer in 30 seconds."
    except Exception as e:
        log(f"Restart error: {e}")
        return "I couldn't initiate restart. You may need administrator privileges."


def sleep_system() -> str:
    """Put the system to sleep/hibernate."""
    import platform
    system = platform.system()

    try:
        if system == "Windows":
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        elif system == "Darwin":
            os.system("pmset sleepnow")
        else:
            os.system("systemctl suspend")

        return "Putting your computer to sleep."
    except Exception as e:
        log(f"Sleep error: {e}")
        return "I couldn't put the system to sleep."


# ══════════════════════════════════════════════════════════════════════════════
# L. REMINDERS (simple in-memory, non-persistent)
# ══════════════════════════════════════════════════════════════════════════════

_reminders: list[dict] = []


def set_reminder(command: str) -> str:
    """
    Parse a simple reminder command and schedule it.
    Example: "remind me to take medicine in 10 minutes"

    Uses threading.Timer for lightweight scheduling.
    Note: Reminders are lost if the program restarts.
    """
    import threading

    # Extract minutes from command using regex
    match = re.search(r"in (\d+) minute", command)
    if not match:
        return (
            "I can set reminders like: 'remind me to take medicine in 10 minutes'. "
            "Please specify the number of minutes."
        )

    minutes = int(match.group(1))
    seconds = minutes * 60

    # Extract the reminder message
    msg_match = re.search(r"remind me (?:to )?(.+?) in \d+", command)
    message = msg_match.group(1).strip() if msg_match else "your reminder"

    def _fire_reminder():
        from assistant.speech import speak as _speak
        _speak(f"Reminder: {message}!")
        print(f"\n  ⏰ REMINDER: {message}\n")

    timer = threading.Timer(seconds, _fire_reminder)
    timer.daemon = True
    timer.start()

    _reminders.append({"message": message, "minutes": minutes})
    log(f"Reminder set: '{message}' in {minutes} minutes.")
    return f"Done! I'll remind you to {message} in {minutes} minutes."


# ══════════════════════════════════════════════════════════════════════════════
# M. LLM FALLBACK (Anthropic Claude API)
# ══════════════════════════════════════════════════════════════════════════════

def ask_llm(question: str) -> str:
    """
    Send an unrecognized question to the Claude API for an intelligent answer.
    Falls back to a helpful message if the API key isn't set.

    Requires: ANTHROPIC_API_KEY in config.py
    Get a free key at: https://console.anthropic.com/
    """
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "YOUR_ANTHROPIC_API_KEY":
        # Graceful fallback when no API key is configured
        return (
            f"I'm not sure about '{question}', but you can ask me to search Google for it. "
            "You can also add an Anthropic API key in config.py so I can answer anything!"
        )

    try:
        headers = {
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        payload = {
            "model": "claude-haiku-4-5-20251001",   # Fast and cheap for voice responses
            "max_tokens": 150,
            "system": (
                "You are Nova, a concise voice assistant. "
                "Answer in 1-3 short sentences suitable for speaking aloud. "
                "No bullet points, no markdown, no lengthy explanations."
            ),
            "messages": [{"role": "user", "content": question}],
        }

        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json=payload,
            timeout=10,
        )

        if response.status_code == 200:
            data = response.json()
            answer = data["content"][0]["text"].strip()
            log(f"LLM response: {answer}")
            return answer
        else:
            log(f"LLM API error {response.status_code}: {response.text}")
            return "I'm having trouble connecting to my knowledge base right now."

    except requests.exceptions.ConnectionError:
        return "I can't reach my AI service. Please check your internet connection."
    except Exception as e:
        log(f"LLM error: {e}")
        return "I ran into an error. Could you try rephrasing your question?"