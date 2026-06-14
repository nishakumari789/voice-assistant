"""
assistant/utils.py
──────────────────
Utility functions used across ARIA modules:
  • log()          – timestamped debug logging
  • print_banner() – startup display
"""

import datetime


def log(message: str):
    """
    Print a timestamped log message (only when DEBUG_MODE is True).

    Args:
        message (str): The message to log.
    """
    # Import here to avoid circular imports
    try:
        from assistant.config import DEBUG_MODE
    except ImportError:
        DEBUG_MODE = True

    if DEBUG_MODE:
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"  [{timestamp}] {message}")


def print_banner():
    """Print the startup ASCII banner."""
    banner = r"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        █████╗ ██████╗ ██╗ █████╗                            ║
║       ██╔══██╗██╔══██╗██║██╔══██╗                           ║
║       ███████║██████╔╝██║███████║                           ║
║       ██╔══██║██╔══██╗██║██╔══██║                           ║
║       ██║  ██║██║  ██║██║██║  ██║                           ║
║       ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝╚═╝  ╚═╝                           ║
║                                                              ║
║        AI Voice Assistant  •  Python 3.10+                  ║
║        Commands: weather, time, search, open app, ask...    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)