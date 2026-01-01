import logging
from datetime import datetime
from django.utils import timezone
from django.db import transaction
from telegram_bot.models import (
    TelegramChat,
    TelegramUser,
    ChatMembership,
    TelegramMessage,
    UserActiveChat,
)
from telegram_bot.services.telegram_client import TelegramClient
from telegram_bot.services.summarization.orchestrator import run_catchup

logger = logging.getLogger(__name__)
telegram_client = TelegramClient()


def handle_group_message(message: dict):
    """
    Handle group/supergroup messages.
    Silent ingestion - no responses sent to the group.
    """
    try:
        with transaction.atomic():
            # Extract chat info
            chat_data = message.get("chat", {})
            chat_id = chat_data.get("id")
            chat_type = chat_data.get("type")
            chat_title = chat_data.get("title")
            chat_username = chat_data.get("username")

            if not chat_id or chat_type not in ("group", "supergroup"):
                logger.warning(f"Invalid group message: {message}")
                return

            # 1. Upsert chat
            chat, _ = TelegramChat.objects.update_or_create(
                telegram_chat_id=chat_id,
                defaults={
                    "type": chat_type,
                    "title": chat_title,
                    "username": chat_username,
                    "is_active": True,
                },
            )

            # 2. Upsert user (if message has a user)
            from_user_data = message.get("from")
            from_user = None
            if from_user_data:
                user_id = from_user_data.get("id")
                if user_id:
                    from_user, _ = TelegramUser.objects.update_or_create(
                        telegram_user_id=user_id,
                        defaults={
                            "username": from_user_data.get("username"),
                            "first_name": from_user_data.get("first_name"),
                            "last_name": from_user_data.get("last_name"),
                            "language_code": from_user_data.get("language_code"),
                        },
                    )

                    # 3. Upsert membership
                    ChatMembership.objects.update_or_create(
                        user=from_user,
                        chat=chat,
                        defaults={
                            "is_active": True,
                            "last_seen_at": timezone.now(),
                        },
                    )

            # 4. Store message
            message_id = message.get("message_id")
            message_date = message.get("date")
            if message_date:
                message_date = timezone.make_aware(
                    datetime.fromtimestamp(message_date)
                )

            # Check for media
            has_media = any(
                key in message
                for key in [
                    "photo",
                    "video",
                    "document",
                    "audio",
                    "voice",
                    "sticker",
                    "animation",
                ]
            )

            text = message.get("text") or message.get("caption")
            caption = message.get("caption")

            # Check for sender_chat (channels forwarded as groups)
            sender_chat = message.get("sender_chat")
            sender_chat_title = sender_chat.get("title") if sender_chat else None

            TelegramMessage.objects.update_or_create(
                chat=chat,
                telegram_message_id=message_id,
                defaults={
                    "from_user": from_user,
                    "sender_chat_title": sender_chat_title,
                    "date": message_date,
                    "text": message.get("text"),
                    "caption": caption,
                    "has_media": has_media,
                    "reply_to_message_id": message.get("reply_to_message", {}).get(
                        "message_id"
                    ),
                    "message_thread_id": message.get("message_thread_id"),
                    "raw_json": message,
                },
            )

            # 5. Update chat.last_message_at
            chat.last_message_at = message_date or timezone.now()
            chat.save(update_fields=["last_message_at"])

    except Exception as e:
        logger.error(f"Error handling group message: {e}", exc_info=True)
        # Don't raise - we want to be resilient to malformed messages


def handle_private_message(message: dict):
    """Route private messages to appropriate command handlers."""
    text = message.get("text", "").strip()

    if text.startswith("/start"):
        handle_start(message)
    elif text.startswith("/groups"):
        handle_groups(message)
    elif text.startswith("/use"):
        handle_use_group(message)
    elif text.startswith("/status"):
        handle_status(message)
    elif text.startswith("/forget"):
        handle_forget(message)
    elif text.startswith("/catchup"):
        handle_catchup(message)
    else:
        send_help(message)


def handle_start(message: dict):
    """Handle /start command."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})

    # Upsert user
    user_id = from_user_data.get("id")
    if user_id:
        TelegramUser.objects.update_or_create(
            telegram_user_id=user_id,
            defaults={
                "username": from_user_data.get("username"),
                "first_name": from_user_data.get("first_name"),
                "last_name": from_user_data.get("last_name"),
                "language_code": from_user_data.get("language_code"),
            },
        )

    welcome_text = (
        "👋 Welcome to Catch-Up Bot!\n\n"
        "I help you catch up on missed group messages.\n\n"
        "Commands:\n"
        "/groups - List your active groups\n"
        "/use <group> - Select a group to catch up on\n"
        "/catchup <hours> - Get summary of last N hours\n"
        "/status - Show your current selection\n"
        "/forget - Clear your selection\n"
        "/start - Show this help\n\n"
        "Start by typing /groups to see your groups."
    )
    telegram_client.send_message(chat_id, welcome_text)


def handle_groups(message: dict):
    """Handle /groups command - show list of groups with inline buttons."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})
    user_id = from_user_data.get("id")

    if not user_id:
        telegram_client.send_message(chat_id, "❌ Could not identify user.")
        return

    # Upsert user first
    user, _ = TelegramUser.objects.update_or_create(
        telegram_user_id=user_id,
        defaults={
            "username": from_user_data.get("username"),
            "first_name": from_user_data.get("first_name"),
            "last_name": from_user_data.get("last_name"),
            "language_code": from_user_data.get("language_code"),
        },
    )

    # Get groups where user is a member and there are messages
    memberships = ChatMembership.objects.filter(
        user=user, is_active=True, chat__is_active=True
    ).select_related("chat")

    # Filter to chats that have messages (last_message_at is not None)
    active_chats = [
        membership.chat
        for membership in memberships
        if membership.chat.last_message_at is not None
    ]

    if not active_chats:
        telegram_client.send_message(
            chat_id,
            "📭 No active groups found. Add me to a group and send some messages!",
        )
        return

    # Create inline keyboard
    keyboard = []
    for chat in active_chats[:50]:  # Telegram limit is 100 buttons, be safe
        chat_display = chat.title or chat.username or f"Chat {chat.telegram_chat_id}"
        keyboard.append(
            [
                {
                    "text": chat_display,
                    "callback_data": f"USE_CHAT:{chat.telegram_chat_id}",
                }
            ]
        )

    reply_markup = {"inline_keyboard": keyboard}

    telegram_client.send_message(
        chat_id,
        "📋 Select a group to catch up on:",
        reply_markup=reply_markup,
    )


def handle_use_group(message: dict):
    """Handle /use command - select a group (legacy text command)."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})
    user_id = from_user_data.get("id")
    text = message.get("text", "").strip()

    if not user_id:
        telegram_client.send_message(chat_id, "❌ Could not identify user.")
        return

    # Parse group ID from command (e.g., /use 123456789)
    parts = text.split()
    if len(parts) < 2:
        telegram_client.send_message(
            chat_id,
            "❌ Usage: /use <group_id>\nOr use /groups to select from a list.",
        )
        return

    try:
        group_chat_id = int(parts[1])
    except ValueError:
        telegram_client.send_message(chat_id, "❌ Invalid group ID.")
        return

    # Find or create user
    user, _ = TelegramUser.objects.get_or_create(
        telegram_user_id=user_id,
        defaults={
            "username": from_user_data.get("username"),
            "first_name": from_user_data.get("first_name"),
            "last_name": from_user_data.get("last_name"),
            "language_code": from_user_data.get("language_code"),
        },
    )

    # Find the chat
    try:
        target_chat = TelegramChat.objects.get(telegram_chat_id=group_chat_id)
    except TelegramChat.DoesNotExist:
        telegram_client.send_message(chat_id, "❌ Group not found.")
        return

    # Update active chat
    UserActiveChat.objects.update_or_create(
        user=user, defaults={"active_chat": target_chat}
    )

    chat_display = (
        target_chat.title or target_chat.username or f"Chat {group_chat_id}"
    )
    telegram_client.send_message(
        chat_id, f"✅ Selected group: {chat_display}\nUse /status to see details."
    )


def handle_use_group_callback(callback_query: dict):
    """Handle callback from inline button selection."""
    data = callback_query.get("data", "")
    chat_id = callback_query["message"]["chat"]["id"]
    callback_query_id = callback_query["id"]
    from_user_data = callback_query.get("from", {})
    user_id = from_user_data.get("id")

    if not data.startswith("USE_CHAT:"):
        telegram_client.answer_callback_query(callback_query_id, "❌ Invalid action.")
        return

    if not user_id:
        telegram_client.answer_callback_query(
            callback_query_id, "❌ Could not identify user."
        )
        return

    # Extract chat ID
    try:
        group_chat_id = int(data.split(":")[1])
    except (ValueError, IndexError):
        telegram_client.answer_callback_query(
            callback_query_id, "❌ Invalid group ID."
        )
        return

    # Find or create user
    user, _ = TelegramUser.objects.get_or_create(
        telegram_user_id=user_id,
        defaults={
            "username": from_user_data.get("username"),
            "first_name": from_user_data.get("first_name"),
            "last_name": from_user_data.get("last_name"),
            "language_code": from_user_data.get("language_code"),
        },
    )

    # Find the chat
    try:
        target_chat = TelegramChat.objects.get(telegram_chat_id=group_chat_id)
    except TelegramChat.DoesNotExist:
        telegram_client.answer_callback_query(
            callback_query_id, "❌ Group not found."
        )
        return

    # Update active chat
    UserActiveChat.objects.update_or_create(
        user=user, defaults={"active_chat": target_chat}
    )

    chat_display = (
        target_chat.title or target_chat.username or f"Chat {group_chat_id}"
    )

    # Answer the callback query
    telegram_client.answer_callback_query(
        callback_query_id, f"✅ Selected: {chat_display}"
    )

    # Edit the message to show confirmation
    message_id = callback_query["message"]["message_id"]
    telegram_client.edit_message_text(
        chat_id,
        message_id,
        f"✅ Selected group: {chat_display}\nUse /status to see details.",
    )


def handle_status(message: dict):
    """Handle /status command - show current selection."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})
    user_id = from_user_data.get("id")

    if not user_id:
        telegram_client.send_message(chat_id, "❌ Could not identify user.")
        return

    try:
        user = TelegramUser.objects.get(telegram_user_id=user_id)
        active_chat = UserActiveChat.objects.get(user=user)
        target_chat = active_chat.active_chat

        if target_chat:
            chat_display = (
                target_chat.title
                or target_chat.username
                or f"Chat {target_chat.telegram_chat_id}"
            )
            message_count = TelegramMessage.objects.filter(chat=target_chat).count()
            status_text = (
                f"📊 Current selection:\n\n"
                f"Group: {chat_display}\n"
                f"Messages stored: {message_count}\n"
                f"Last message: {target_chat.last_message_at or 'Never'}\n\n"
                f"Use /groups to change selection."
            )
        else:
            status_text = (
                "📊 No group selected.\n\n"
                "Use /groups to select a group to catch up on."
            )
    except (TelegramUser.DoesNotExist, UserActiveChat.DoesNotExist):
        status_text = (
            "📊 No group selected.\n\n"
            "Use /groups to select a group to catch up on."
        )

    telegram_client.send_message(chat_id, status_text)


def handle_forget(message: dict):
    """Handle /forget command - clear current selection."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})
    user_id = from_user_data.get("id")

    if not user_id:
        telegram_client.send_message(chat_id, "❌ Could not identify user.")
        return

    try:
        user = TelegramUser.objects.get(telegram_user_id=user_id)
        UserActiveChat.objects.filter(user=user).delete()
        telegram_client.send_message(
            chat_id, "✅ Selection cleared. Use /groups to select a new group."
        )
    except TelegramUser.DoesNotExist:
        telegram_client.send_message(chat_id, "✅ No selection to clear.")


def handle_catchup(message: dict):
    """Handle /catchup command - generate summary for selected group."""
    chat_id = message["chat"]["id"]
    from_user_data = message.get("from", {})
    user_id = from_user_data.get("id")
    text = message.get("text", "").strip()

    if not user_id:
        telegram_client.send_message(chat_id, "❌ Could not identify user.")
        return

    # Parse hours from command (e.g., /catchup 3h or /catchup 3)
    parts = text.split()
    hours = 3  # Default to 3 hours

    if len(parts) > 1:
        try:
            hours_str = parts[1].rstrip("hH")
            hours = int(hours_str)
            if hours < 1 or hours > 168:  # Max 1 week
                telegram_client.send_message(
                    chat_id, "❌ Hours must be between 1 and 168 (1 week)."
                )
                return
        except (ValueError, IndexError):
            telegram_client.send_message(
                chat_id, "❌ Invalid hours. Usage: /catchup 3h or /catchup 3"
            )
            return

    # Get user and active chat
    try:
        user = TelegramUser.objects.get(telegram_user_id=user_id)
    except TelegramUser.DoesNotExist:
        telegram_client.send_message(
            chat_id, "❌ User not found. Please use /start first."
        )
        return

    try:
        user_active_chat = UserActiveChat.objects.get(user=user)
        active_chat = user_active_chat.active_chat
    except UserActiveChat.DoesNotExist:
        telegram_client.send_message(
            chat_id,
            "❌ No group selected. Use /groups to select a group first.",
        )
        return

    if not active_chat:
        telegram_client.send_message(
            chat_id,
            "❌ No group selected. Use /groups to select a group first.",
        )
        return

    # Send processing message
    telegram_client.send_message(
        chat_id, f"⏳ Generating summary for the last {hours} hour(s)..."
    )

    # Run catchup
    summary, error = run_catchup(active_chat, hours)

    if error:
        telegram_client.send_message(chat_id, f"❌ {error}")
        return

    if not summary:
        telegram_client.send_message(chat_id, "❌ Failed to generate summary.")
        return

    # Send summary (Telegram has a 4096 character limit per message)
    if len(summary) > 4000:
        # Split into chunks if too long
        chunk_size = 4000
        chunks = [summary[i : i + chunk_size] for i in range(0, len(summary), chunk_size)]
        for i, chunk in enumerate(chunks):
            prefix = f"📋 Summary (part {i+1}/{len(chunks)}):\n\n" if len(chunks) > 1 else "📋 Summary:\n\n"
            telegram_client.send_message(chat_id, prefix + chunk)
    else:
        telegram_client.send_message(chat_id, f"📋 Summary:\n\n{summary}")


def send_help(message: dict):
    """Send help message for unrecognized commands."""
    chat_id = message["chat"]["id"]
    help_text = (
        "❓ Unknown command.\n\n"
        "Available commands:\n"
        "/start - Welcome message\n"
        "/groups - List your active groups\n"
        "/use <group_id> - Select a group (or use /groups)\n"
        "/catchup <hours> - Get summary of last N hours\n"
        "/status - Show your current selection\n"
        "/forget - Clear your selection"
    )
    telegram_client.send_message(chat_id, help_text)

