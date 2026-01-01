import re

LOW_SIGNAL_PATTERNS = [
    r"^ok$",
    r"^thanks?$",
    r"^lol$",
    r"^👍+$",
    r"^yes$",
]


def is_low_signal(text: str) -> bool:
    """
    Check if a message is low-signal noise.

    Args:
        text: Message text to check

    Returns:
        bool: True if message is low-signal, False otherwise
    """
    if not text or len(text.strip()) < 4:
        return True

    text_lower = text.lower().strip()
    return any(re.match(pattern, text_lower) for pattern in LOW_SIGNAL_PATTERNS)

