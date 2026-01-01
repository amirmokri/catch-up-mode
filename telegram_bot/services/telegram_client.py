import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class TelegramClient:
    """Single integration point with Telegram Bot API."""

    BASE_URL = "https://api.telegram.org/bot"

    def __init__(self, token=None):
        self.token = token or settings.TELEGRAM_BOT_TOKEN
        self.base_url = f"{self.BASE_URL}{self.token}"

    def send_message(self, chat_id, text, reply_markup=None, parse_mode=None):
        """
        Send a text message to a chat.

        Args:
            chat_id: Telegram chat ID
            text: Message text
            reply_markup: Inline keyboard markup (dict)
            parse_mode: Parse mode (e.g., 'HTML', 'Markdown')

        Returns:
            dict: Telegram API response
        """
        url = f"{self.base_url}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": text,
        }
        if reply_markup:
            data["reply_markup"] = reply_markup
        if parse_mode:
            data["parse_mode"] = parse_mode

        try:
            response = requests.post(url, json=data, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send message to {chat_id}: {e}")
            raise

    def answer_callback_query(self, callback_query_id, text=None, show_alert=False):
        """
        Answer a callback query from an inline button.

        Args:
            callback_query_id: Callback query ID from the update
            text: Optional text to show to the user
            show_alert: If True, show as alert instead of notification
        """
        url = f"{self.base_url}/answerCallbackQuery"
        data = {
            "callback_query_id": callback_query_id,
        }
        if text:
            data["text"] = text
        if show_alert:
            data["show_alert"] = show_alert

        try:
            response = requests.post(url, json=data, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to answer callback query {callback_query_id}: {e}")
            raise

    def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        """
        Edit an existing message.

        Args:
            chat_id: Telegram chat ID
            message_id: Message ID to edit
            text: New text
            reply_markup: New inline keyboard markup (dict)
        """
        url = f"{self.base_url}/editMessageText"
        data = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
        }
        if reply_markup:
            data["reply_markup"] = reply_markup

        try:
            response = requests.post(url, json=data, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to edit message {message_id} in {chat_id}: {e}")
            raise

