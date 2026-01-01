from django.urls import path
from telegram_bot import views

urlpatterns = [
    path('webhook/<str:token>/', views.telegram_webhook, name='telegram_webhook'),
]

