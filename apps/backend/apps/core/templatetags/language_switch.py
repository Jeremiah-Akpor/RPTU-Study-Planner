from __future__ import annotations

from urllib.parse import urlsplit

from django import template
from django.conf import settings

register = template.Library()


def _build_redirect_path(path: str, target_code: str) -> str:
    """Return the current path with the language prefix swapped to ``target_code``."""

    leading_slash = path.startswith("/")
    trailing_slash = path.endswith("/") and path != "/"

    parts = [segment for segment in path.split("/") if segment]
    language_codes = {code for code, _ in settings.LANGUAGES}
    default_code = settings.LANGUAGE_CODE.split("-")[0]

    if parts and parts[0] in language_codes:
        # Remove the current language segment; we'll add back the target if needed
        parts.pop(0)

    if target_code != default_code:
        parts.insert(0, target_code)

    new_path = ("/" if leading_slash else "") + "/".join(parts)
    if trailing_slash and not new_path.endswith("/"):
        new_path += "/"

    if not new_path:
        new_path = f"/{target_code}/"

    return new_path


@register.simple_tag(takes_context=True)
def language_switch_next(context: dict, target_code: str) -> str:
    """Compute the ``next`` URL for the language switch form."""

    request = context.get("request")
    if request is None:
        return "/"

    full_path = request.get_full_path()
    split = urlsplit(full_path)

    new_path = _build_redirect_path(split.path or "/", target_code)
    if split.query:
        new_path = f"{new_path}?{split.query}"
    if split.fragment:
        new_path = f"{new_path}#{split.fragment}"

    return new_path
