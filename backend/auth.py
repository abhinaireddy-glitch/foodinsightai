
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone
from contextlib import closing
from typing import Literal

import jwt

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError

from dotenv import load_dotenv
from email_validator import validate_email, EmailNotValidError

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pydantic import BaseModel, Field

from backend.database import get_db


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")

ALGORITHM = "HS256"
TOKEN_HOURS = 8

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

password_hasher = PasswordHasher()
security = HTTPBearer(auto_error=False)

DUMMY_HASH = password_hasher.hash("unused-dummy-password")

DietType = Literal[
    "Not specified",
    "Vegetarian",
    "Vegan",
    "Non-vegetarian",
    "Pescatarian",
    "High protein",
    "Low carbohydrate"
]


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class PreferencesRequest(BaseModel):
    dietary_preference: DietType = "Not specified"
    exclude_allergens: list[str] = Field(
        default_factory=list, max_length=8
    )
    max_calories: float | None = Field(default=None, ge=0)
    min_protein: float | None = Field(default=None, ge=0)


def get_secret():
    if len(SECRET_KEY) < 32 or SECRET_KEY.startswith("REPLACE_"):
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured"
        )
    return SECRET_KEY


def normalize_email(email):
    try:
        return validate_email(
            email.strip(),
            check_deliverability=False
        ).normalized.lower()

    except EmailNotValidError:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid email address"
        )


def create_token(user_id):
    now = datetime.now(timezone.utc)

    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(hours=TOKEN_HOURS),
            "iss": "FoodInsightAI"
        },
        get_secret(),
        algorithm=ALGORITHM
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            get_secret(),
            algorithms=[ALGORITHM],
            issuer="FoodInsightAI",
            options={"require": ["sub", "exp", "iat", "iss"]}
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login session",
            headers={"WWW-Authenticate": "Bearer"}
        )

    with closing(get_db()) as conn:
        user = conn.execute("""
            SELECT user_id, name, email,
                   dietary_preference,
                   max_calories, min_protein,
                   created_at
            FROM users
            WHERE user_id = ?
            AND password_hash IS NOT NULL
        """, (user_id,)).fetchone()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="User account not found"
            )

        return dict(user)


def get_profile(user_id):
    with closing(get_db()) as conn:
        user = conn.execute("""
            SELECT user_id, name, email,
                   dietary_preference,
                   max_calories, min_protein,
                   created_at
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        if user is None:
            raise HTTPException(404, "User not found")

        allergies = conn.execute("""
            SELECT a.allergen_name
            FROM user_allergies ua
            JOIN allergens a
                ON ua.allergen_id = a.allergen_id
            WHERE ua.user_id = ?
            ORDER BY a.allergen_name
        """, (user_id,)).fetchall()

        profile = dict(user)

        profile["exclude_allergens"] = [
            row["allergen_name"] for row in allergies
        ]

        return profile


@router.post("/signup", status_code=201)
def signup(request: SignupRequest):
    get_secret()

    name = request.name.strip()
    email = normalize_email(request.email)

    if len(name) < 2:
        raise HTTPException(400, "Please enter your full name")

    if not request.password.strip():
        raise HTTPException(400, "Password cannot be blank")

    hashed_password = password_hasher.hash(request.password)

    try:
        with closing(get_db()) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO users (
                        name, email, password_hash,
                        dietary_preference, created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    name,
                    email,
                    hashed_password,
                    "Not specified",
                    datetime.now(timezone.utc).isoformat()
                ))

                user_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    return {
        "message": "Account created successfully",
        "access_token": create_token(user_id),
        "token_type": "bearer",
        "user": get_profile(user_id)
    }


@router.post("/login")
def login(request: LoginRequest):
    get_secret()
    email = normalize_email(request.email)

    with closing(get_db()) as conn:
        user = conn.execute("""
            SELECT user_id, password_hash
            FROM users
            WHERE email = ? COLLATE NOCASE
            AND password_hash IS NOT NULL
        """, (email,)).fetchone()

        stored_hash = (
            user["password_hash"] if user else DUMMY_HASH
        )

        try:
            password_hasher.verify(
                stored_hash,
                request.password
            )
        except (VerificationError, InvalidHashError):
            raise HTTPException(
                status_code=401,
                detail="Incorrect email or password"
            )

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Incorrect email or password"
            )

        user_id = user["user_id"]

    return {
        "message": "Login successful",
        "access_token": create_token(user_id),
        "token_type": "bearer",
        "user": get_profile(user_id)
    }


@router.get("/me")
def profile(user=Depends(get_current_user)):
    return get_profile(user["user_id"])


@router.put("/preferences")
def save_preferences(
    request: PreferencesRequest,
    user=Depends(get_current_user)
):
    user_id = user["user_id"]

    with closing(get_db()) as conn:
        available = {
            row["allergen_name"].lower(): row["allergen_id"]
            for row in conn.execute("""
                SELECT allergen_id, allergen_name
                FROM allergens
            """)
        }

        requested = {
            name.strip().lower()
            for name in request.exclude_allergens
        }

        unknown = requested - available.keys()

        if unknown:
            raise HTTPException(
                status_code=400,
                detail="Unknown allergen: " + ", ".join(sorted(unknown))
            )

        with conn:
            conn.execute("""
                UPDATE users
                SET dietary_preference = ?,
                    max_calories = ?,
                    min_protein = ?
                WHERE user_id = ?
            """, (
                request.dietary_preference,
                request.max_calories,
                request.min_protein,
                user_id
            ))

            conn.execute("""
                DELETE FROM user_allergies
                WHERE user_id = ?
            """, (user_id,))

            conn.executemany("""
                INSERT INTO user_allergies
                (user_id, allergen_id)
                VALUES (?, ?)
            """, [
                (user_id, available[name])
                for name in sorted(requested)
            ])

    return {
        "message": "Preferences saved successfully",
        "user": get_profile(user_id)
    }
