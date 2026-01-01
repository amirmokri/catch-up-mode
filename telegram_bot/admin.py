from django.contrib import admin
from .models import TelegramChat, TelegramUser, ChatMembership, TelegramMessage, UserActiveChat


@admin.register(TelegramChat)
class TelegramChatAdmin(admin.ModelAdmin):
    list_display = ('telegram_chat_id', 'type', 'title', 'is_active', 'last_message_at', 'created_at')
    list_filter = ('type', 'is_active')
    search_fields = ('title', 'username', 'telegram_chat_id')


@admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ('telegram_user_id', 'username', 'first_name', 'last_name', 'created_at')
    search_fields = ('username', 'first_name', 'last_name', 'telegram_user_id')


@admin.register(ChatMembership)
class ChatMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'chat', 'is_active', 'first_seen_at', 'last_seen_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'chat__title')


@admin.register(TelegramMessage)
class TelegramMessageAdmin(admin.ModelAdmin):
    list_display = ('telegram_message_id', 'chat', 'from_user', 'date', 'has_media', 'is_low_signal')
    list_filter = ('has_media', 'is_low_signal', 'date')
    search_fields = ('text', 'caption', 'chat__title')
    date_hierarchy = 'date'


@admin.register(UserActiveChat)
class UserActiveChatAdmin(admin.ModelAdmin):
    list_display = ('user', 'active_chat', 'updated_at')
    search_fields = ('user__username', 'active_chat__title')

