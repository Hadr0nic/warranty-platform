from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import RedirectView

from accounts import views as accounts
from comments.views import comment_create_view
from repairs.views import repair_create

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", repair_create, name="repair_create"),
    path("dashboard/", accounts.dashboard, name="dashboard"),
    path("signup/", accounts.signup, name="signup"),
    path("accounts/login/", accounts.request_login, name="login"),
    path("login/", RedirectView.as_view(pattern_name="login", query_string=True)),
    path("logout/", auth_views.LogoutView.as_view(next_page="/"), name="logout"),
    path("accounts/token-login/<str:token>/", accounts.token_login, name="token_login"),
    path(
        "accounts/request-password-reset/",
        accounts.request_password_reset,
        name="request_password_reset",
    ),
    path(
        "accounts/reset-password/<str:token>/",
        accounts.reset_password,
        name="reset_password",
    ),
    path("create/<int:repair_id>/", comment_create_view, name="comment_create"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
