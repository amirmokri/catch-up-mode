from django.db import models


class TelegramChat(models.Model):
    telegram_chat_id = models.BigIntegerField(unique=True)
    type = models.CharField(max_length=32)
    title = models.CharField(max_length=255, null=True, blank=True)
    username = models.CharField(max_length=255, null=True, blank=True)

    is_active = models.BooleanField(default=True)
    last_message_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title or self.username or self.telegram_chat_id} ({self.type})"


class TelegramUser(models.Model):
    telegram_user_id = models.BigIntegerField(unique=True)
    username = models.CharField(max_length=255, null=True, blank=True)
    first_name = models.CharField(max_length=255, null=True, blank=True)
    last_name = models.CharField(max_length=255, null=True, blank=True)
    language_code = models.CharField(max_length=16, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name or ''} {self.last_name or ''} (@{self.username})" if self.username else f"{self.first_name or ''} {self.last_name or ''} ({self.telegram_user_id})"


class ChatMembership(models.Model):
    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE)
    chat = models.ForeignKey(TelegramChat, on_delete=models.CASCADE)

    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("user", "chat")

    def __str__(self):
        return f"{self.user} in {self.chat}"


class TelegramMessage(models.Model):
    chat = models.ForeignKey(TelegramChat, on_delete=models.CASCADE)
    telegram_message_id = models.IntegerField()
    from_user = models.ForeignKey(
        TelegramUser, null=True, blank=True, on_delete=models.SET_NULL
    )

    sender_chat_title = models.CharField(max_length=255, null=True, blank=True)

    date = models.DateTimeField()
    text = models.TextField(null=True, blank=True)
    caption = models.TextField(null=True, blank=True)

    has_media = models.BooleanField(default=False)
    is_low_signal = models.BooleanField(default=False)

    reply_to_message_id = models.IntegerField(null=True, blank=True)
    message_thread_id = models.IntegerField(null=True, blank=True)

    raw_json = models.JSONField(null=True, blank=True)

    class Meta:
        unique_together = ("chat", "telegram_message_id")
        indexes = [
            models.Index(fields=["chat", "date"]),
        ]

    def __str__(self):
        preview = (self.text or self.caption or "")[:50]
        return f"Message {self.telegram_message_id} in {self.chat}: {preview}..."


class UserActiveChat(models.Model):
    user = models.OneToOneField(TelegramUser, on_delete=models.CASCADE)
    active_chat = models.ForeignKey(
        TelegramChat, null=True, blank=True, on_delete=models.SET_NULL
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} -> {self.active_chat}"

