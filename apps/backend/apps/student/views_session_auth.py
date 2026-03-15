# apps/backend/apps/student/views_session_auth.py
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET
from apps.core.utils.auth_settings import get_auth_mode, get_student_only_idp


@require_GET
def auth_config(request):
    auth_mode = get_auth_mode()
    student_only_idp = get_student_only_idp()

    # you can also include advisor/admin start urls later if you want
    return JsonResponse(
        {
            "auth_mode": auth_mode,
            "student_idp_only": student_only_idp,
            "student_oidc_start_url": "/auth/start/student/",
        }
    )

@require_GET
@ensure_csrf_cookie
def csrf(request):
    """
    Ensures the CSRF cookie is set, and returns the token.
    Next.js calls this once before POSTing login.
    """
    token = get_token(request)
    return JsonResponse({"csrfToken": token}, status=200)

@require_POST
def session_login(request):
    import json

    # 1) Enforce IDP-only mode (students must not use password login)
    # Use settings if you stored these there; otherwise fall back to env.
    auth_mode = get_auth_mode()
    student_only_idp = get_student_only_idp()

    if auth_mode == "oidc" and student_only_idp:
        return JsonResponse({"ok": False, "error": "password_login_disabled"}, status=403)

    # 2) Parse payload
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "error": "invalid_json"}, status=400)

    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not email or not password:
        return JsonResponse({"ok": False, "error": "missing_credentials"}, status=400)

    # 3) Authenticate
    user = authenticate(request, username=email, password=password)
    if user is None:
        return JsonResponse({"ok": False, "error": "invalid_credentials"}, status=400)

    # 4) Finalize role intent safely:
    # - If advisor/admin flow already set requested_role in session, keep it.
    # - Otherwise, default to student on successful login.
    if "requested_role" not in request.session:
        request.session["requested_role"] = (payload.get("requested_role") or "student").lower() or "student"

    login(request, user)

    return JsonResponse(
        {"ok": True, "requested_role": request.session.get("requested_role", "student")},
        status=200,
    )


@require_POST
def session_logout(request):
    logout(request)
    return JsonResponse({"ok": True}, status=200)


@require_GET
def me(request):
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
        },
        status=200,
    )


@require_POST
def set_requested_role(request, role: str):
    role = (role or "student").lower()
    if role not in ("student", "advisor", "admin"):
        return JsonResponse({"ok": False, "error": "invalid_role"}, status=400)

    request.session["requested_role"] = role
    return JsonResponse({"ok": True, "requested_role": role}, status=200)
