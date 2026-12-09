import json
import logging

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import ai, cutting

log = logging.getLogger(__name__)

MAX_HISTORY = 16          # сообщений в истории, которую пересылает браузер
MAX_MESSAGE_CHARS = 1500
MAX_TOTAL_CHARS = 12000


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR") or "unknown"


def _hit(key, limit, window):
    """Счётчик запросов в кэше. True — лимит исчерпан."""
    if cache.add(key, 1, window):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
        return False
    return count > limit


def _json_body(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _language(data):
    lang = data.get("lang")
    codes = {code for code, _name in settings.LANGUAGES}
    return lang if lang in codes else settings.LANGUAGE_CODE


def calculator_page(request):
    from orders.views import order_form_context

    context = order_form_context()
    context["calculator_page"] = True
    return render(request, "assistant/calculator.html", context)


@require_POST
def calc_api(request):
    data = _json_body(request)
    if data is None:
        return JsonResponse({"error": "bad request"}, status=400)
    with translation.override(_language(data)):
        if _hit(f"calc-rate:{_client_ip(request)}", 120, 600):
            return JsonResponse({"error": _("Слишком много запросов. Подождите пару минут.")}, status=429)
        try:
            result = cutting.calculate(
                data.get("parts"),
                sheet_length=data.get("sheet_length") or ai.sheet_formats()[0]["length"],
                sheet_width=data.get("sheet_width") or ai.sheet_formats()[0]["width"],
                kerf=ai.kerf_mm(),
                trim=ai.trim_mm(),
            )
        except cutting.CuttingError as exc:
            return JsonResponse({"error": _("Проверьте размеры деталей."), "detail": str(exc)}, status=400)
    return JsonResponse(result)


def _clean_history(raw):
    """Проверяет историю диалога из браузера: чередование ролей, длина, последний — клиент."""
    if not isinstance(raw, list) or not raw:
        return None
    raw = raw[-MAX_HISTORY:]
    history = []
    for item in raw:
        if not isinstance(item, dict):
            return None
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            return None
        content = content.strip()[:MAX_MESSAGE_CHARS]
        if not content:
            return None
        history.append({"role": role, "content": content})
    while history and history[0]["role"] != "user":
        history.pop(0)
    if not history or history[-1]["role"] != "user":
        return None
    for a, b in zip(history, history[1:]):
        if a["role"] == b["role"]:
            return None
    while sum(len(m["content"]) for m in history) > MAX_TOTAL_CHARS and len(history) > 1:
        history = history[2:]
    return history


@require_POST
def chat_api(request):
    data = _json_body(request)
    if data is None:
        return JsonResponse({"error": "bad request"}, status=400)
    lang = _language(data)
    with translation.override(lang):
        unavailable = {
            "error": _("Консультант сейчас недоступен. Посчитайте листы в калькуляторе или напишите нам в WhatsApp."),
            "unavailable": True,
        }
        if not ai.is_enabled():
            return JsonResponse(unavailable, status=503)
        history = _clean_history(data.get("messages"))
        if history is None:
            return JsonResponse({"error": "bad request"}, status=400)
        if _hit(f"chat-rate:{_client_ip(request)}", settings.ASSISTANT_RATE_LIMIT, settings.ASSISTANT_RATE_WINDOW):
            return JsonResponse({"error": _("Вы отправили много сообщений подряд. Напишите нам в WhatsApp — ответим лично.")}, status=429)
        day_key = f"chat-day:{timezone.localdate().isoformat()}"
        if _hit(day_key, settings.ASSISTANT_DAILY_LIMIT, 60 * 60 * 26):
            return JsonResponse(unavailable, status=503)
        try:
            answer = ai.chat(history, lang)
        except ai.AssistantUnavailable:
            return JsonResponse(unavailable, status=503)
        reply = answer["reply"] or _("Не получилось ответить на этот вопрос. Напишите нам в WhatsApp — мастер ответит лично.")
    return JsonResponse({"reply": reply, "cutting": answer["cutting"]})
