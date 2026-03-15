# apps/backend/apps/student/views_auth.py
from django.conf import settings
from django.contrib.auth import logout
from .models import RoleAccess
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode
import os

from apps.core.utils.auth_settings import get_auth_mode, get_oidc_provider

# -----------------------------
# Logging setup
# -----------------------------
import logging

logger = logging.getLogger(__name__)
# -----------------------------


def _oidc_provider_id() -> str:
    # Generic: this is the allauth openid_connect provider_id
    return get_oidc_provider() or "university"


def _auth_mode() -> str:
    return get_auth_mode()


def oidc_login_redirect(provider_id: str, next_url: str) -> str:
    q = urlencode({"process": "login", "next": next_url})
    # allauth openid_connect URL pattern
    return f"/accounts/oidc/{provider_id}/login/?{q}"


def _frontend_next(request) -> str:
    # where user returns after login
    return request.GET.get("next") or getattr(
        settings, "FRONTEND_URL", "http://localhost:3000"
    )


def with_next(url: str, next_url: str) -> str:
    if not next_url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}next={next_url}"


def _start_login(request: HttpRequest, role: str, next_url: str) -> HttpResponse:
    role = (role or "").strip()
    next_url = (next_url or "").strip()

    logger.info(
        "auth_start: login initiated role=%s next=%s",
        role,
        next_url,
    )

    # Store intent in anonymous session (works pre-login)
    request.session["requested_role"] = role

    mode = _auth_mode()

    logger.debug(
        "auth_start: auth mode resolved role=%s mode=%s",
        role,
        mode,
    )

    # If local mode, do not redirect to OIDC — just send user to frontend login
    if mode == "local":
        redirect_url = with_next("/login", next_url)
        logger.info(
            "auth_start: local login redirect role=%s url=%s",
            role,
            redirect_url,
        )
        return redirect(redirect_url)

    # OIDC mode: redirect into allauth OIDC login
    provider_id = _oidc_provider_id()
    redirect_url = oidc_login_redirect(provider_id, next_url)
    callback_url = request.build_absolute_uri(
        f"/accounts/oidc/{provider_id}/login/callback/"
    )
    logger.info(
        "OIDC DEBUG: computed callback_url=%s scheme=%s host=%s",
        callback_url,
        request.scheme,
        request.get_host(),
    )
    logger.info(
        "OIDC DEBUG headers: xfp=%s host=%s xfh=%s",
        request.META.get("HTTP_X_FORWARDED_PROTO"),
        request.get_host(),
        request.META.get("HTTP_X_FORWARDED_HOST"),
    )

    logger.info(
        "auth_start: oidc redirect role=%s provider=%s next=%s",
        role,
        provider_id,
        next_url,
    )

    return redirect(redirect_url)

def _safe_next_path(raw: str, fallback="/planner") -> str:
    raw = (raw or "").strip()
    if not raw:
        return fallback
    if not raw.startswith("/") or raw.startswith("//"):
        return fallback
    return raw

def auth_start_student(request: HttpRequest) -> HttpResponse:
    next_url = _safe_next_path(request.GET.get("next"), fallback="/en/planner")
    return _start_login(request, role="student", next_url=next_url)


def auth_start_advisor(request: HttpRequest) -> HttpResponse:
    return _start_login(request, role="advisor", next_url="/advisor")


def auth_start_admin(request: HttpRequest) -> HttpResponse:
    admin_path = os.getenv("DJANGO_ADMIN_URL_PATH", "admin").strip("/")
    # Admins should land in the Django admin UI.
    if _auth_mode() == "local":
        request.session["requested_role"] = "admin"
        return redirect(f"/{admin_path}/")

    return _start_login(request, role="admin", next_url=f"/{admin_path}/")


def auth_logout(request):
    next_url = _frontend_next(request)
    logout(request)
    return redirect(next_url)


def auth_me(request):
    if not request.user.is_authenticated:
        return JsonResponse({"authenticated": False}, status=200)

    return JsonResponse(
        {
            "authenticated": True,
            "user": {
                "id": request.user.id,
                "email": request.user.email,
                "username": request.user.get_username(),
                "is_staff": request.user.is_staff,
            },
            # expose what entrypoint they used (optional)
            "requested_role": request.session.get("requested_role"),
        },
        status=200,
    )


def auth_status(request):
    """
    Called by frontend after login.
    Returns role intent + whether access is approved.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"authenticated": False}, status=200)

    requested = request.session.get("requested_role", "student")

    # Students are always allowed (MVP)
    if requested == "student":
        return JsonResponse(
            {
                "authenticated": True,
                "requested_role": "student",
                "access": {"status": "approved"},
            },
            status=200,
        )

    # Advisor/Admin require approval
    ra, _ = RoleAccess.objects.get_or_create(
        user=request.user,
        defaults={"role": requested, "status": RoleAccess.Status.PENDING},
    )

    # If user tries to request a different privileged role later, keep it strict:
    if ra.role != requested:
        return JsonResponse(
            {
                "authenticated": True,
                "requested_role": requested,
                "access": {"status": "rejected", "reason": "role_mismatch"},
            },
            status=200,
        )

    return JsonResponse(
        {
            "authenticated": True,
            "requested_role": requested,
            "access": {"status": ra.status},
        },
        status=200,
    )
