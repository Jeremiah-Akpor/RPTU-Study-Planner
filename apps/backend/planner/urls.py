"""
URL configuration for planner project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

import os
from django.conf.urls.static import static
from django.conf import settings
import apps.core.views
from django.contrib import admin
from django.urls import include, path, re_path
from apps.api.views import api
from dotenv import load_dotenv
from django.conf.urls.i18n import i18n_patterns
from apps.rules import views as rule_views
from apps.student import views_auth
from apps.student import views_session_auth as sess

load_dotenv()

ADMIN_URL = os.environ.get("DJANGO_ADMIN_URL_PATH", "admin").strip("/")
ADVISOR_PATH = os.environ.get("ADVISOR_PATH", "advisor").strip("/")
AUTH_START_PREFIX = os.environ.get("AUTH_START_PREFIX", "auth/start").strip("/")


urlpatterns = [
    path("api/", api.urls, name="api"),
    path("i18n/", include("django.conf.urls.i18n")),
    
    # Auth entrypoints (no i18n prefix)
    path("accounts/", include("allauth.urls")),
    path(
        f"{AUTH_START_PREFIX}/student/",
        views_auth.auth_start_student,
        name="auth_start_student",
    ),
    path(
        f"{AUTH_START_PREFIX}/{ADVISOR_PATH}/",
        views_auth.auth_start_advisor,
        name="auth_start_advisor",
    ),
    path(
        f"{AUTH_START_PREFIX}/{ADMIN_URL}/",
        views_auth.auth_start_admin,
        name="auth_start_admin",
    ),
    # Useful utilities
    path("auth/csrf/", sess.csrf, name="auth_csrf"),
    path("auth/session/login/", sess.session_login, name="auth_session_login"),
    path("auth/session/logout/", sess.session_logout, name="auth_session_logout"),
    path("auth/me/", sess.me, name="auth_me"),
    path("auth/start/<str:role>/", sess.set_requested_role, name="auth_set_requested_role"),
    path("auth/config/", sess.auth_config, name="auth_config"),


] + i18n_patterns(
    path(f"{ADMIN_URL}/", admin.site.urls),
    path("rosetta/", include("rosetta.urls")),
    path("create-metrics", rule_views.create_metrics, name="create-metrics"),
    prefix_default_language=False,
)

if settings.DEBUG:
    # static files (images, css, javascript, etc.)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
