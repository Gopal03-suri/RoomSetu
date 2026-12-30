"""
DRF Authentication class for verifying Firebase ID tokens.
Rejects missing, malformed, revoked, or expired Firebase tokens with HTTP 401.
Never trusts client-supplied UID, email, or role claims without cryptographic verification.
"""

import logging
from rest_framework import authentication, exceptions
from django.contrib.auth import get_user_model
from .firebase_admin import verify_firebase_token, get_firebase_admin

logger = logging.getLogger(__name__)
User = get_user_model()


class FirebaseAuthentication(authentication.BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).decode('utf-8')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None

        token = parts[1].strip()
        if not token:
            raise exceptions.AuthenticationFailed('Authentication token is missing.')

        # If Firebase Admin SDK is not initialized, let JWTAuthentication attempt
        # to validate a signed Django SimpleJWT token (never trust unsigned tokens).
        if get_firebase_admin() is None:
            return None

        # Quick heuristic: SimpleJWT tokens issued by Django contain 'token_type'
        # while Firebase ID tokens have issuer 'https://securetoken.google.com/...'
        # We verify strictly with Firebase Admin SDK first.
        try:
            claims = verify_firebase_token(token)
        except ValueError as exc:
            # Check if this is actually a Django SimpleJWT token (e.g., for legacy password accounts)
            if self._looks_like_django_jwt(token):
                return None
            logger.warning('Rejected Firebase token: %s', exc)
            raise exceptions.AuthenticationFailed(str(exc))

        firebase_uid = claims.get('uid')
        email = (claims.get('email') or '').strip().lower()
        if not firebase_uid:
            raise exceptions.AuthenticationFailed('Invalid Firebase token: missing uid.')

        user = User.objects.filter(firebase_uid=firebase_uid).first()
        if user is None and email and claims.get('email_verified'):
            # Safely link an existing registered account only when Firebase confirms email_verified
            user = User.objects.filter(email__iexact=email).first()
            if user and not user.firebase_uid:
                user.firebase_uid = firebase_uid
                user.save(update_fields=['firebase_uid'])

        if user is None:
            raise exceptions.AuthenticationFailed(
                'Account is not registered in RoomSetu backend. Please complete registration.'
            )

        if not user.is_active:
            raise exceptions.AuthenticationFailed('User account is disabled.')

        # Attach verified claims on request for downstream views
        request.firebase_claims = claims
        return (user, token)

    def authenticate_header(self, request):
        return self.keyword

    @staticmethod
    def _looks_like_django_jwt(token: str) -> bool:
        """
        Read-only header/claim shape check strictly to decide whether to delegate
        verification to SimpleJWTAuthentication (which cryptographically verifies it).
        Does NOT trust any claim!
        """
        import base64
        import json
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return False
            payload_b64 = parts[1] + '=' * (-len(parts[1]) % 4)
            payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode('utf-8')))
            return payload.get('token_type') == 'access' and 'user_id' in payload
        except Exception:
            return False
