import hmac
from datetime import timedelta

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.core.timeutil import utcnow

bearer = HTTPBearer(auto_error=False)


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), settings.app_password.encode())


def create_token() -> str:
    payload = {"sub": "owner", "exp": utcnow() + timedelta(days=settings.jwt_expire_days)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def require_auth(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    return "owner"


def require_cron(x_cron_secret: str | None = Header(default=None)) -> None:
    if not x_cron_secret or not hmac.compare_digest(x_cron_secret, settings.cron_secret):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad cron secret")


def require_auth_or_cron(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    x_cron_secret: str | None = Header(default=None),
) -> None:
    if x_cron_secret and hmac.compare_digest(x_cron_secret, settings.cron_secret):
        return
    require_auth(creds)
