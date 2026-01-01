from datetime import timedelta
from django.utils import timezone
from telegram_bot.models import TelegramMessage, TelegramChat


def fetch_messages(chat: TelegramChat, hours: int) -> list:
    """
    Fetch messages from a chat within the specified time window.

    Args:
        chat: TelegramChat instance
        hours: Number of hours to look back

    Returns:
        list: List of TelegramMessage objects ordered by date
    """
    since = timezone.now() - timedelta(hours=hours)

    return list(
        TelegramMessage.objects.filter(
            chat=chat,
            date__gte=since,
        )
        .exclude(text__isnull=True, caption__isnull=True)
        .order_by("date")
    )

