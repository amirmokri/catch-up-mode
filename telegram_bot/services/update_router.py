import logging
from telegram_bot.services.command_handlers import (
    handle_group_message,
    handle_private_message,
    handle_use_group_callback,
)

logger = logging.getLogger(__name__)


def route_update(update: dict):
    """
    Route Telegram updates to appropriate handlers.
    This is the traffic controller of the system.
    """
    try:
        if "message" in update:
            message = update["message"]
            chat_type = message.get("chat", {}).get("type")

            if chat_type == "private":
                handle_private_message(message)
            elif chat_type in ("group", "supergroup"):
                handle_group_message(message)
            else:
                logger.warning(f"Unhandled chat type: {chat_type}")

        elif "callback_query" in update:
            # Handle inline button callbacks
            callback_query = update["callback_query"]
            data = callback_query.get("data", "")

            if data.startswith("USE_CHAT:"):
                handle_use_group_callback(callback_query)
            else:
                logger.warning(f"Unhandled callback data: {data}")

        elif "my_chat_member" in update:
            handle_bot_membership_update(update["my_chat_member"])

        else:
            logger.debug(f"Unhandled update type: {update.keys()}")

    except Exception as e:
        logger.error(f"Error routing update: {e}", exc_info=True)


def handle_bot_membership_update(update: dict):
    """
    Handle bot being added/removed from groups.
    Updates chat.is_active accordingly.
    """
    from django.utils import timezone
    from telegram_bot.models import TelegramChat

    try:
        chat_data = update.get("chat", {})
        new_status = update.get("new_chat_member", {}).get("status")

        chat_id = chat_data.get("id")
        if not chat_id:
            return

        # Update chat active status
        if new_status in ("member", "administrator"):
            TelegramChat.objects.filter(telegram_chat_id=chat_id).update(
                is_active=True
            )
        elif new_status in ("left", "kicked"):
            TelegramChat.objects.filter(telegram_chat_id=chat_id).update(
                is_active=False
            )

    except Exception as e:
        logger.error(f"Error handling bot membership update: {e}", exc_info=True)

