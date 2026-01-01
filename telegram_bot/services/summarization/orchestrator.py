import logging
from telegram_bot.models import TelegramChat
from .fetcher import fetch_messages
from .noise_filter import is_low_signal
from .chunker import chunk_messages
from .extractor import extract_structure
from .summarizer import summarize

logger = logging.getLogger(__name__)


def run_catchup(chat: TelegramChat, hours: int) -> tuple[str | None, str | None]:
    """
    Orchestrate the catch-up summarization pipeline.

    Args:
        chat: TelegramChat instance to summarize
        hours: Number of hours to look back

    Returns:
        tuple: (summary_text, error_message)
               If successful: (summary, None)
               If error: (None, error_message)
    """
    try:
        # 1. Fetch messages
        messages = fetch_messages(chat, hours)

        # 2. Guardrail: minimum message threshold
        if len(messages) < 15:
            return None, "Not enough activity to summarize. Need at least 15 messages."

        # 3. Filter low-signal messages
        clean = [
            m for m in messages
            if not is_low_signal(m.text or m.caption or "")
        ]

        if len(clean) < 10:
            return None, "Not enough meaningful messages to summarize."

        # 4. Chunk messages by time gaps
        chunks = chunk_messages(clean)

        if not chunks:
            return None, "No conversation chunks found."

        # 5. Extract structured data
        structured = extract_structure(chunks)

        if not structured:
            return None, "Could not extract structured information from conversations."

        # 6. Generate human-readable summary
        summary = summarize(structured)

        return summary, None

    except Exception as e:
        logger.error(f"Error in run_catchup: {e}", exc_info=True)
        return None, f"An error occurred while generating summary: {str(e)}"

