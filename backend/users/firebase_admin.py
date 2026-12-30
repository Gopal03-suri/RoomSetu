"""
Firebase Admin SDK Setup for Django Backend
This module initializes Firebase Admin for server-side token verification.
Never falls back to unverified token decoding.
"""

import os
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

_firebase_admin = None


def get_firebase_admin():
    """
    Get or initialize Firebase Admin SDK instance.
    Uses service account file or environment variable credentials.
    """
    global _firebase_admin

    if _firebase_admin is not None:
        return _firebase_admin

    try:
        import firebase_admin
        from firebase_admin import credentials

        # Check if already initialized elsewhere
        if firebase_admin._apps:
            _firebase_admin = firebase_admin.get_app()
            return _firebase_admin

        firebase_creds = getattr(settings, 'FIREBASE_CONFIG', None)

        if firebase_creds:
            cred = credentials.Certificate(firebase_creds)
        else:
            firebase_json = os.environ.get('FIREBASE_SERVICE_ACCOUNT_JSON')
            if firebase_json:
                cred_dict = json.loads(firebase_json)
                cred = credentials.Certificate(cred_dict)
            else:
                service_account_path = getattr(settings, 'FIREBASE_SERVICE_ACCOUNT_PATH', None)
                if service_account_path and os.path.exists(service_account_path):
                    cred = credentials.Certificate(service_account_path)
                else:
                    logger.warning(
                        "Firebase service account credentials not found. "
                        "Firebase ID token verification will fail closed (HTTP 401)."
                    )
                    return None

        _firebase_admin = firebase_admin.initialize_app(cred)
        logger.info("Firebase Admin SDK initialized successfully")
        return _firebase_admin

    except Exception as e:
        logger.error(f"Failed to initialize Firebase Admin: {str(e)}")
        return None


def verify_firebase_token(id_token: str) -> dict:
    """
    Cryptographically verify a Firebase ID token and return decoded claims.
    Checks signature, audience, issuer, expiration, and revocation status.
    Raises ValueError if verification fails or Admin SDK is unavailable.
    """
    if not id_token or not isinstance(id_token, str):
        raise ValueError("ID token is required")

    app = get_firebase_admin()
    if app is None:
        raise ValueError(
            "Firebase Admin SDK is not configured on the server. Token cannot be verified."
        )

    from firebase_admin import auth

    try:
        decoded_token = auth.verify_id_token(id_token, app=app, check_revoked=True)
        firebase_info = decoded_token.get('firebase') or {}
        return {
            'uid': decoded_token.get('uid'),
            'phone_number': decoded_token.get('phone_number'),
            'email': decoded_token.get('email'),
            'email_verified': decoded_token.get('email_verified', False),
            'name': decoded_token.get('name', ''),
            'sign_in_provider': firebase_info.get('sign_in_provider', ''),
            'firebase_uid': decoded_token.get('uid'),
        }
    except auth.RevokedIdTokenError:
        raise ValueError("Token has been revoked. Please sign in again.")
    except auth.ExpiredIdTokenError:
        raise ValueError("Token has expired. Please sign in again.")
    except auth.UserDisabledError:
        raise ValueError("User account is disabled.")
    except auth.InvalidIdTokenError:
        raise ValueError("Invalid Firebase ID token.")
    except Exception as e:
        logger.error(f"Firebase token verification error: {str(e)}")
        raise ValueError("Token verification failed.")


def get_user_by_phone(phone_number: str) -> dict:
    from firebase_admin import auth

    app = get_firebase_admin()
    if app is None:
        return None
    try:
        user = auth.get_user_by_phone_number(phone_number, app=app)
        return {
            'uid': user.uid,
            'phone_number': user.phone_number,
            'email': user.email,
            'email_verified': user.email_verified,
            'disabled': user.disabled,
        }
    except auth.UserNotFoundError:
        return None
    except Exception as e:
        logger.error(f"Error getting Firebase user by phone: {str(e)}")
        return None


def create_custom_token(uid: str, additional_claims: dict = None) -> str:
    from firebase_admin import auth

    app = get_firebase_admin()
    if app is None:
        raise ValueError("Firebase Admin SDK is not configured.")
    custom_token = auth.create_custom_token(
        uid=uid,
        additional_claims=additional_claims or {},
        app=app,
    )
    return custom_token.decode('utf-8') if isinstance(custom_token, bytes) else custom_token


get_firebase_admin()
