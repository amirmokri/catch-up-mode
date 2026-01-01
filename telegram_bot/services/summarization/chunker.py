from datetime import timedelta

MAX_GAP = timedelta(minutes=8)


def chunk_messages(messages: list) -> list:
    """
    Group messages into conversation chunks based on time gaps.
    This avoids topic bleeding between unrelated conversations.

    Args:
        messages: List of TelegramMessage objects ordered by date

    Returns:
        list: List of chunks, where each chunk is a list of messages
    """
    chunks = []
    current = []
    last_time = None

    for msg in messages:
        if last_time and msg.date - last_time > MAX_GAP:
            if current:
                chunks.append(current)
            current = []

        current.append(msg)
        last_time = msg.date

    if current:
        chunks.append(current)

    return chunks

