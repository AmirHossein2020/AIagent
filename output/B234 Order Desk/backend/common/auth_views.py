"""Session authentication endpoints (D5a). No registration, no password reset."""

from django.contrib.auth import authenticate, logout as django_logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.errors import NotAuthenticated


def _session(user):
    return {
        "authenticated": bool(user and user.is_authenticated),
        "user": (
            {
                "id": user.id,
                "username": user.username,
                "is_staff": bool(user.is_staff),
                "tenant_id": getattr(user, "tenant_id", None),
            }
            if user and user.is_authenticated
            else None
        ),
        "csrf_token": "",
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.middleware.csrf import get_token

        return Response({"csrf_token": get_token(request)})


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from django.middleware.csrf import get_token

        payload = _session(getattr(request, "user", None))
        payload["csrf_token"] = get_token(request)
        return Response(payload)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from django.contrib.auth import login
        from django.middleware.csrf import get_token

        username = str(request.data.get("username") or "")
        password = str(request.data.get("password") or "")
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            raise NotAuthenticated("Invalid credentials.")
        login(request, user)
        payload = _session(user)
        payload["csrf_token"] = get_token(request)
        return Response(payload)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        django_logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
