from __future__ import annotations

from typing import Any, Iterable

from django import template

register = template.Library()


@register.simple_tag(name="is_active_path")
def is_active_path(request, link: str | None) -> bool:
    if not request or not link:
        return False
    path = getattr(request, "path", "") or ""
    return path.startswith(str(link))


@register.simple_tag(name="has_active_path")
def has_active_path(request, items: Iterable[dict[str, Any]] | None) -> bool:
    if not request or not items:
        return False
    path = getattr(request, "path", "") or ""
    for item in items:
        link = item.get("link") or item.get("link_callback")
        if link and path.startswith(str(link)):
            return True
    return False
