from __future__ import annotations

from django.conf import settings
from django.db.utils import OperationalError, ProgrammingError

from apps.core.models import AuthSettings


def _get_auth_settings() -> AuthSettings | None:
    try:
        return AuthSettings.objects.order_by("-updated_at").first()
    except (OperationalError, ProgrammingError):
        # Database/table may not be ready during migrations or startup.
        return None


def get_auth_mode() -> str:
    obj = _get_auth_settings()
    if obj and obj.auth_mode:
        return obj.auth_mode.lower()
    return getattr(settings, "AUTH_MODE", "local").lower()


def get_student_only_idp() -> bool:
    obj = _get_auth_settings()
    if obj is not None:
        return bool(obj.student_only_idp)
    return bool(getattr(settings, "AUTH_STUDENT_ONLY_IDP", False))


def get_oidc_provider() -> str:
    return getattr(settings, "OIDC_PROVIDER", "university").strip()


def get_oidc_display_name() -> str:
    return getattr(settings, "OIDC_DISPLAY_NAME", "University SSO").strip()


def get_oidc_client_id() -> str:
    return getattr(settings, "OIDC_CLIENT_ID", "")


def get_oidc_client_secret() -> str:
    return getattr(settings, "OIDC_CLIENT_SECRET", "")


def get_oidc_issuer() -> str:
    return getattr(settings, "OIDC_ISSUER", "").rstrip("/")
