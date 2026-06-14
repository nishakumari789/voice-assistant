"""
assistant/brain.py
──────────────────
The "brain" of ARIA.
Parses spoken commands and routes them to the correct handler module.

Flow:
    listen() → text → process_command() → handler → response text → speak()

Command categories handled:
    1. Greetings & small talk
    2. Time & date
    3. Web search & browser control
    4. Application launcher
    5. Weather
    6. General Q&A  (via Claude API — falls back gracefully if offline)
    7. System control (shutdown, restart, volume — Windows/macOS/Linux)
    8. Suggestions / ideas
    9. Jokes
"""

import re
from assistant.utils import log

# Import handler modules (each handles one domain)
from assistant import handlers


def process_command(command: str) -> str:
    """
    Central dispatcher: takes a command string and returns a response string.

    Args:
        command (str): Lowercase text from STT, e.g. "what's the weather in delhi"

    Returns:
        str: Response to be spoken, or "" to stay silent.
    """
    command = command.strip().lower()
    log(f"Processing command: '{command}'")

    if not command:
        return ""

    # ── 1. Greetings ────────────────────────────────────────────────────────
    if _matches(command, [
        "hello", "hi", "hey", "good morning", "good evening",
        "good afternoon", "good night", "howdy", "what's up", "whats up"
    ]):
        return handlers.greet()

    # ── 2. Identity ─────────────────────────────────────────────────────────
    if _matches(command, [
        "who are you", "what are you", "your name", "introduce yourself",
        "what can you do", "help", "your features", "your capabilities"
    ]):
        return handlers.identity()

    # ── 3. Time ─────────────────────────────────────────────────────────────
    if _matches(command, ["what time", "current time", "tell me the time", "time is it"]):
        return handlers.get_time()

    # ── 4. Date ─────────────────────────────────────────────────────────────
    if _matches(command, ["what date", "today's date", "what day", "which day", "day is it"]):
        return handlers.get_date()

    # ── 5. Weather ──────────────────────────────────────────────────────────
    if _matches(command, ["weather", "temperature", "forecast", "how hot", "how cold"]):
        # Extract city if mentioned: "weather in mumbai" → "mumbai"
        city = _extract_after(command, ["weather in", "temperature in", "forecast for"])
        return handlers.get_weather(city)

    # ── 6. Google Search ────────────────────────────────────────────────────
    if _matches(command, ["search for", "google", "search", "look up", "find information"]):
        query = _extract_after(command, ["search for", "google search", "search", "look up"])
        return handlers.google_search(query)

    # ── 7. YouTube ──────────────────────────────────────────────────────────
    if _matches(command, ["youtube", "play on youtube", "watch", "open youtube"]):
        query = _extract_after(command, ["play on youtube", "watch", "youtube", "play"])
        return handlers.open_youtube(query)

    # ── 8. Open Website ─────────────────────────────────────────────────────
    if _matches(command, [
        "open website", "go to", "navigate to", "visit",
        "open google", "open facebook", "open twitter", "open instagram",
        "open github", "open stackoverflow", "open wikipedia"
    ]):
        site = _extract_after(command, ["open website", "go to", "navigate to", "visit", "open"])
        return handlers.open_website(site)

    # ── 9. Open Application ─────────────────────────────────────────────────
    if _matches(command, [
        "open notepad", "open calculator", "open chrome", "open firefox",
        "open vs code", "open terminal", "open file manager", "open paint",
        "launch", "start application", "open app"
    ]):
        app = _extract_after(command, ["open", "launch", "start"])
        return handlers.open_application(app)

    # ── 10. Jokes ───────────────────────────────────────────────────────────
    if _matches(command, ["tell me a joke", "joke", "make me laugh", "funny"]):
        return handlers.tell_joke()

    # ── 11. System Control ──────────────────────────────────────────────────
    if _matches(command, ["shutdown", "shut down", "turn off computer", "power off"]):
        return handlers.shutdown_system()

    if _matches(command, ["restart", "reboot", "restart computer"]):
        return handlers.restart_system()

    if _matches(command, ["sleep", "hibernate", "sleep mode"]):
        return handlers.sleep_system()

    # ── 12. Suggestions / Ideas ─────────────────────────────────────────────
    if _matches(command, [
        "what should i do", "suggest something", "i'm bored", "i am bored",
        "give me an idea", "suggest an idea", "recommend something"
    ]):
        return handlers.suggest_idea()

    # ── 13. Wikipedia / Knowledge ──────────────────────────────────────────
    if _matches(command, ["who is", "what is", "tell me about", "explain", "define"]):
        topic = _extract_after(command, ["who is", "what is", "tell me about", "explain", "define"])
        return handlers.wikipedia_search(topic)

    # ── 14. News ────────────────────────────────────────────────────────────
    if _matches(command, ["news", "latest news", "top headlines", "what's happening"]):
        return handlers.get_news()

    # ── 15. Math / Calculator ───────────────────────────────────────────────
    if _matches(command, ["calculate", "what is", "how much is"]):
        expr = _extract_after(command, ["calculate", "what is", "how much is"])
        result = handlers.calculate(expr)
        if result:
            return result

    # ── 16. Set Reminder ────────────────────────────────────────────────────
    if _matches(command, ["remind me", "set a reminder", "set reminder"]):
        return handlers.set_reminder(command)

    # ── 17. Fallback: Ask Claude LLM ────────────────────────────────────────
    log("No specific handler matched. Falling back to LLM.")
    return handlers.ask_llm(command)


# ── Helper Functions ──────────────────────────────────────────────────────────

def _matches(command: str, keywords: list[str]) -> bool:
    """
    Returns True if any keyword is found in the command string.
    Uses word-boundary-aware matching.
    """
    for kw in keywords:
        # Use regex word boundary so "open" doesn't match "reopened"
        if re.search(r'\b' + re.escape(kw) + r'\b', command):
            return True
    return False


def _extract_after(command: str, prefixes: list[str]) -> str:
    """
    Extracts the portion of the command that comes after a matched prefix.

    Example:
        _extract_after("search for python tutorials", ["search for"])
        → "python tutorials"
    """
    for prefix in prefixes:
        pattern = r'\b' + re.escape(prefix) + r'\s+(.*)'
        match = re.search(pattern, command)
        if match:
            return match.group(1).strip()
    return command  # Return full command if no prefix matched