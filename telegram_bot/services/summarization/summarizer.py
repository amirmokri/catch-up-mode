import os
import logging
from telegram_bot.services.ai.client import AIClient
from .prompts import SUMMARY_PROMPT

logger = logging.getLogger(__name__)

ai = AIClient()


def summarize(structured_data: list) -> str:
    """
    Generate a human-readable summary from structured extraction data.

    Args:
        structured_data: List of structured extraction data from extract_structure()

    Returns:
        str: Human-readable summary text
    """
    try:
        return ai.chat(
            model=os.getenv("AI_MODEL_SUMMARY", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": str(structured_data)},
            ],
        )
    except Exception as e:
        logger.error(f"Error in summarize: {e}", exc_info=True)
        raise

