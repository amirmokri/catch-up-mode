import json
import os
import logging
from telegram_bot.services.ai.client import AIClient
from .prompts import EXTRACT_PROMPT

logger = logging.getLogger(__name__)

ai = AIClient()


def extract_structure(chunks: list) -> list:
    """
    Extract structured facts from conversation chunks using AI.
    This is where hallucination is controlled.

    Args:
        chunks: List of message chunks, where each chunk is a list of TelegramMessage objects

    Returns:
        list: Structured data extracted from chunks
    """
    payload = []

    for i, chunk in enumerate(chunks):
        chunk_messages = []
        for msg in chunk:
            author = "unknown"
            if msg.from_user:
                author = msg.from_user.username or msg.from_user.first_name or "unknown"
            elif msg.sender_chat_title:
                author = msg.sender_chat_title

            text = msg.text or msg.caption or ""
            chunk_messages.append({
                "author": author,
                "text": text,
            })

        payload.append({
            "chunk_id": i,
            "messages": chunk_messages,
        })

    try:
        response = ai.chat(
            model=os.getenv("AI_MODEL_EXTRACT", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": EXTRACT_PROMPT},
                {"role": "user", "content": json.dumps(payload)},
            ],
        )

        # Parse JSON response
        return json.loads(response)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse AI extraction response as JSON: {e}")
        logger.error(f"Response was: {response}")
        # Return empty structure on parse error
        return []
    except Exception as e:
        logger.error(f"Error in extract_structure: {e}", exc_info=True)
        raise

