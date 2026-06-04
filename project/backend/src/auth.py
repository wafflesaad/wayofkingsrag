from datetime import datetime, timedelta, timezone
import hashlib

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import config
from .db import get_db
from .models import User

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user: User) -> str:
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not set.")

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=config.ACCESS_TOKEN_MINUTES
    )
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "type": "access",
        "exp": expires,
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def create_refresh_token(user: User) -> str:
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not set.")

    expires = datetime.now(timezone.utc) + timedelta(days=config.REFRESH_TOKEN_DAYS)
    payload = {
        "sub": str(user.id),
        "type": "refresh",
        "exp": expires,
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not set.")

    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        return None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_current_user_optional(
    request: Request, db: Session = Depends(get_db)
) -> User | None:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.lower().startswith("bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return None

    payload = decode_token(token)
    if not payload:
        return None

    if payload.get("type") != "access":
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    return db.query(User).filter(User.id == int(user_id)).first()


def get_current_user(
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return user
