"""
Legacy mock SMS OTP views have been disabled for security.
Use verified Firebase Phone Authentication via /api/users/verify-phone-login/.
"""

from rest_framework import generics, status, permissions
from rest_framework.response import Response


class _DisabledOTPView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        return Response(
            {
                'error': 'Mock OTP authentication is disabled. '
                'Use Firebase Phone Authentication with /api/users/verify-phone-login/.'
            },
            status=status.HTTP_410_GONE,
        )


class RegisterView(_DisabledOTPView):
    pass


class VerifyOTPView(_DisabledOTPView):
    pass


class ResendOTPView(_DisabledOTPView):
    pass
