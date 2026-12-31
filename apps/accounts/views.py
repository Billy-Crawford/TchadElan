"""Vues API pour l'inscription, l'activation e-mail et l'authentification JWT."""

from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.serializers import (
    AdminLoginChallengeResponseSerializer,
    AdminVerify2FASerializer,
    LoginResponseSerializer,
    LoginSerializer,
    LogoutSerializer,
    MessageResponseSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)
from apps.accounts.services import (
    authenticate_user,
    confirm_password_reset,
    initiate_admin_2fa_login,
    register_student,
    request_password_reset,
    resend_verification_email,
    verify_admin_2fa_challenge,
    verify_email_code,
)


class AuthThrottleMixin:
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class RegisterView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Inscription d'un nouvel élève",
        request=RegisterSerializer,
        responses={201: UserSerializer},
    )
    def post(self, request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = register_student(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            accept_terms=data["accept_terms"],
            phone=data.get("phone"),
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class VerifyEmailView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Activation de l'adresse e-mail via code à 6 chiffres",
        request=VerifyEmailSerializer,
        responses={200: UserSerializer},
    )
    def post(self, request) -> Response:
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_email_code(
            email=serializer.validated_data["email"],
            code=serializer.validated_data["code"],
        )
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class ResendVerificationView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Renvoi du code d'activation e-mail à 6 chiffres",
        request=ResendVerificationSerializer,
        responses={200: MessageResponseSerializer},
    )
    def post(self, request) -> Response:
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resend_verification_email(serializer.validated_data["email"])
        return Response(
            {
                "detail": (
                    "Si un compte non activé correspond à cette adresse, "
                    "un code d'activation à 6 chiffres vient d'être envoyé."
                )
            },
            status=status.HTTP_200_OK,
        )


class LoginView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Connexion par e-mail ou téléphone",
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            401: OpenApiResponse(description="Identifiants invalides"),
            403: OpenApiResponse(description="E-mail non activé"),
        },
    )
    def post(self, request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_user(
            identifier=serializer.validated_data["identifier"],
            password=serializer.validated_data["password"],
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class ThrottledTokenRefreshView(AuthThrottleMixin, TokenRefreshView):
    """Rafraîchissement JWT protégé par le rate-limiting auth."""


class AdminLoginView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification Admin (2FA)"],
        summary="Étape 1 admin : vérifie mot de passe et envoie un code 2FA par e-mail",
        request=LoginSerializer,
        responses={200: AdminLoginChallengeResponseSerializer},
    )
    def post(self, request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        challenge, _ = initiate_admin_2fa_login(
            identifier=serializer.validated_data["identifier"],
            password=serializer.validated_data["password"],
        )
        ttl_seconds = getattr(settings, "ADMIN_2FA_TTL_MINUTES", 5) * 60
        return Response(
            {
                "challenge_id": str(challenge.id),
                "requires_2fa": True,
                "expires_in_seconds": ttl_seconds,
                "detail": (
                    "Un code de vérification à 6 chiffres vient d'être envoyé "
                    "à votre adresse e-mail."
                ),
            },
            status=status.HTTP_200_OK,
        )


class AdminVerify2FAView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification Admin (2FA)"],
        summary="Étape 2 connexion admin : valide le code 2FA et délivre les jetons JWT",
        request=AdminVerify2FASerializer,
        responses={200: LoginResponseSerializer},
    )
    def post(self, request) -> Response:
        serializer = AdminVerify2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_admin_2fa_challenge(
            challenge_id=serializer.validated_data["challenge_id"],
            code=serializer.validated_data["code"],
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Demander un code à 6 chiffres pour réinitialiser son mot de passe",
        request=PasswordResetRequestSerializer,
        responses={200: MessageResponseSerializer},
    )
    def post(self, request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data["email"])
        return Response(
            {
                "detail": (
                    "Si un compte actif correspond à cette adresse, un code de "
                    "réinitialisation à 6 chiffres vient d'être envoyé."
                )
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Authentification"],
        summary="Valider le code 6 chiffres et définir un nouveau mot de passe",
        request=PasswordResetConfirmSerializer,
        responses={200: MessageResponseSerializer},
    )
    def post(self, request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        confirm_password_reset(
            email=data["email"],
            code=data["code"],
            new_password=data["new_password"],
        )
        return Response(
            {"detail": "Votre mot de passe a été réinitialisé avec succès."},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentification"],
        summary="Déconnexion (révocation du refresh token)",
        request=LogoutSerializer,
        responses={204: None},
    )
    def post(self, request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Refresh token invalide."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeAccountView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentification"],
        summary="Informations du compte connecté",
        responses={200: UserSerializer},
    )
    def get(self, request) -> Response:
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
