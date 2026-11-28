import jwt

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User
from schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    AuthResponse
)
from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

bearer_scheme = HTTPBearer(auto_error=False)

DUMMY_HASH = hash_password("unused-dummy-password-123")


def unauthorized(message="Invalid or expired credentials."):
    return HTTPException(
        status_code=401,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise unauthorized("Authentication required.")

    try:
        user_id = decode_access_token(
            credentials.credentials
        )
    except jwt.InvalidTokenError:
        raise unauthorized()

    user = db.get(User, user_id)

    if user is None:
        raise unauthorized()

    return user


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower()

    existing = db.scalar(
        select(User).where(User.email == email)
    )

    if existing:
        raise HTTPException(
            409,
            "An account with this email already exists."
        )

    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password)
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Unable to create account with this email."
        )

    db.refresh(user)

    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user)
    )


@router.post("/login", response_model=AuthResponse)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    hashed = user.password_hash if user else DUMMY_HASH
    valid = verify_password(data.password, hashed)

    if user is None or not valid:
        raise unauthorized("Incorrect email or password.")

    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
def current_user(
    user: User = Depends(get_current_user)
):
    return user
