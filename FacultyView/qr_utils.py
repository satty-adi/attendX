import secrets
import jwt
from datetime import datetime, timedelta
from django.conf import settings

def generate_qr_token(expiry_seconds=15):
    """Generate a JWT token for QR code with expiration"""
    payload = {
        'token': secrets.token_urlsafe(32),
        'exp': datetime.utcnow() + timedelta(seconds=expiry_seconds),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

def verify_qr_token(token):
    """Verify a QR token and check if it's expired"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        return True, payload
    except jwt.ExpiredSignatureError:
        return False, "QR code has expired"
    except jwt.InvalidTokenError:
        return False, "Invalid QR code"