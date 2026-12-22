import os
import re
import jwt

from datetime import datetime, timedelta, timezone

from fastapi import (
    APIRouter, Depends, HTTPException
)
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
from pwdlib import PasswordHash

from sqlalchemy import String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column, Session

from app.database import Base, get_db

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

SECRET = os.environ.get("JWT_SECRET", "")

if len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be securely configured")

ISSUER = "DemandLens"
AUDIENCE = "DemandLens-API"

password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash("DemandLens-invalid-account")
bearer = HTTPBearer(auto_error=False)


class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(100))

    email: Mapped[str] = mapped_column(
        String(254),
        unique=True,
        index=True
    )

    password_hash: Mapped[str] = mapped_column(String(255))


class RegisterInput(BaseModel):

    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)


class LoginInput(BaseModel):

    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


def normalize_email(email):

    email = email.strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Invalid email address")

    return email


def public_user(user):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email
    }


def token_response(user):

    now = datetime.now(timezone.utc)

    token = jwt.encode(
        {
            "sub": str(user.id),
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now,
            "exp": now + timedelta(hours=1)
        },
        SECRET,
        algorithm="HS256"
    )

    return {
        "token": token,
        "token_type": "bearer",
        "user": public_user(user)
    }


def current_user(
    credentials=Depends(bearer),
    db: Session = Depends(get_db)
):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired session",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    try:

        payload = jwt.decode(
            credentials.credentials,
            SECRET,
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": ["sub", "iat", "exp", "iss", "aud"]
            }
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise unauthorized

    user = db.get(User, user_id)

    if user is None:
        raise unauthorized

    return user


@router.post("/register", status_code=201)
def register(
    data: RegisterInput,
    db: Session = Depends(get_db)
):

    email = normalize_email(data.email)
    name = data.name.strip()

    if len(name) < 2:
        raise HTTPException(400, "Invalid name")

    user = User(
        name=name,
        email=email,
        password_hash=password_hasher.hash(data.password)
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")

    return token_response(user)


@router.post("/login")
def login(
    data: LoginInput,
    db: Session = Depends(get_db)
):

    email = normalize_email(data.email)

    user = db.scalar(
        select(User).where(User.email == email)
    )

    stored_hash = user.password_hash if user else dummy_hash

    valid = password_hasher.verify(
        data.password,
        stored_hash
    )

    if user is None or not valid:
        raise HTTPException(401, "Invalid email or password")

    return token_response(user)


@router.get("/me")
def me(user: User = Depends(current_user)):

    return public_user(user)
