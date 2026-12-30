"""Routes d'authentification (/api/v1/auth/)."""

from django.urls import path

from apps.accounts.views import (
    AdminLoginView,
    AdminVerify2FAView,
    LoginView,
    LogoutView,
    MeAccountView,
    RegisterView,
    ResendVerificationView,
    ThrottledTokenRefreshView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path(
        "resend-verification/",
        ResendVerificationView.as_view(),
        name="auth-resend-verification",
    ),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("admin/login/", AdminLoginView.as_view(), name="auth-admin-login"),
    path("admin/verify-2fa/", AdminVerify2FAView.as_view(), name="auth-admin-verify-2fa"),
    path("token/refresh/", ThrottledTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeAccountView.as_view(), name="auth-me"),
]
