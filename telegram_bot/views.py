import json
import logging
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from telegram_bot.services.update_router import route_update

logger = logging.getLogger(__name__)


@csrf_exempt
def telegram_webhook(request, token):
    """
    Telegram webhook endpoint.
    HTTP layer only - no business logic here.
    """
    # Validate token
    if token != settings.TELEGRAM_BOT_TOKEN:
        logger.warning(f"Invalid webhook token: {token}")
        return HttpResponseForbidden()

    try:
        # Parse update
        update = json.loads(request.body.decode("utf-8"))
        
        # Route to appropriate handler
        route_update(update)
        
        return JsonResponse({"ok": True})
    
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in webhook: {e}")
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)
    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        # Still return 200 to prevent Telegram from retrying
        return JsonResponse({"ok": False, "error": str(e)})

