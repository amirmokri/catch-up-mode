import os
import logging
from openai import OpenAI
import requests

logger = logging.getLogger(__name__)


class AIClient:
    """
    AI provider abstraction layer.
    Switch between OpenAI and DeepSeek via .env only.
    """

    def __init__(self):
        self.provider = os.getenv("AI_PROVIDER", "openai")
        self.temperature = float(os.getenv("AI_TEMPERATURE", "0.2"))
        self.max_tokens = int(os.getenv("AI_MAX_TOKENS", "1200"))

        if self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is required")
            self.client = OpenAI(api_key=api_key)
        elif self.provider == "deepseek":
            # DeepSeek uses direct HTTP requests
            pass
        else:
            raise ValueError(f"Unsupported AI_PROVIDER: {self.provider}")

    def chat(self, model: str, messages: list) -> str:
        """
        Send a chat completion request to the AI provider.

        Args:
            model: Model name to use
            messages: List of message dicts with 'role' and 'content' keys

        Returns:
            str: Response content from the AI
        """
        if self.provider == "openai":
            return self._openai_chat(model, messages)
        elif self.provider == "deepseek":
            return self._deepseek_chat(model, messages)
        else:
            raise ValueError(f"Unsupported AI_PROVIDER: {self.provider}")

    def _openai_chat(self, model: str, messages: list) -> str:
        """Handle OpenAI API calls."""
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            raise

    def _deepseek_chat(self, model: str, messages: list) -> str:
        """Handle DeepSeek API calls via HTTP."""
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY environment variable is required")

        try:
            response = requests.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": self.temperature,
                    "max_tokens": self.max_tokens,
                },
                timeout=30,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}", exc_info=True)
            raise

