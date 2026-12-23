"""Unit tests for authentication, bcrypt hashing, and JWT validation (FR-08, FR-09, FR-11)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sqlite3

import jwt
import pytest

from auth import auth_service
from auth.jwt_handler import JWTHandler
from tests.conftest import TEST_JWT_SECRET
from utils.exceptions import AuthenticationError, ConflictError, ValidationError


def test_hash_password_uses_salted_bcrypt_and_verifies() -> None:
    raw = "CampusPass#2026"
    hash_a = auth_service.hash_password(raw)
    hash_b = auth_service.hash_password(raw)

    assert hash_a != raw
    assert hash_a.startswith("$2")
    assert hash_a != hash_b  # distinct random salts
    assert auth_service.verify_password(raw, hash_a) is True
    assert auth_service.verify_password("WrongPass#2026", hash_a) is False
    assert auth_service.verify_password(raw, "not-a-valid-bcrypt-hash") is False


def test_register_student_validates_inputs_and_blocks_duplicates(
    db_conn: sqlite3.Connection,
) -> None:
    user = auth_service.register_student(
        db_conn,
        username="sara_dev",
        email="sara@uni.edu",
        password="ValidPassword123",
        preferred_session_hours=2.0,
    )
    assert user["username"] == "sara_dev"
    assert user["email"] == "sara@uni.edu"
    assert user["role"] == "student"
    assert "password_hash" not in user

    # Confirm DB stores hash, never plaintext
    row = db_conn.execute(
        "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
    ).fetchone()
    assert row is not None
    stored_hash = row["password_hash"] if hasattr(row, "keys") else row[0]
    assert stored_hash != "ValidPassword123"
    assert str(stored_hash).startswith("$2")

    # Duplicate username and duplicate email blocked
    with pytest.raises(ConflictError):
        auth_service.register_student(
            db_conn,
            username="sara_dev",
            email="other@uni.edu",
            password="ValidPassword123",
        )
    with pytest.raises(ConflictError):
        auth_service.register_student(
            db_conn,
            username="other_user",
            email="sara@uni.edu",
            password="ValidPassword123",
        )


@pytest.mark.parametrize(
    "username,email,password",
    [
        ("ab", "ok@uni.edu", "ValidPass123"),           # username too short
        ("bad user!", "ok@uni.edu", "ValidPass123"),    # invalid chars
        ("valid_u", "not-an-email", "ValidPass123"),    # invalid email
        ("valid_u", "ok@uni.edu", "short1"),            # password < 8 chars
        ("valid_u", "ok@uni.edu", "x" * 73),            # password > 72 bytes
    ],
)
def test_register_student_rejects_invalid_fields(
    db_conn: sqlite3.Connection,
    username: str,
    email: str,
    password: str,
) -> None:
    with pytest.raises(ValidationError):
        auth_service.register_student(
            db_conn, username=username, email=email, password=password
        )


def test_login_succeeds_with_username_or_email_and_rejects_bad_creds(
    db_conn: sqlite3.Connection,
    jwt_handler: JWTHandler,
) -> None:
    auth_service.register_student(
        db_conn,
        username="omar_std",
        email="omar@uni.edu",
        password="CorrectPassword99",
    )

    by_user = auth_service.login(
        db_conn,
        identifier="omar_std",
        password="CorrectPassword99",
        jwt_handler=jwt_handler,
    )
    by_email = auth_service.login(
        db_conn,
        identifier="omar@uni.edu",
        password="CorrectPassword99",
        jwt_handler=jwt_handler,
    )
    assert by_user["access_token"]
    assert by_email["access_token"]
    assert "password_hash" not in by_user["user"]

    with pytest.raises(AuthenticationError):
        auth_service.login(
            db_conn,
            identifier="omar_std",
            password="WrongPassword99",
            jwt_handler=jwt_handler,
        )
    with pytest.raises(AuthenticationError):
        auth_service.login(
            db_conn,
            identifier="ghost_user",
            password="CorrectPassword99",
            jwt_handler=jwt_handler,
        )


def test_jwt_claims_and_expiry_are_correct(jwt_handler: JWTHandler) -> None:
    token = jwt_handler.create_access_token(user_id=42, role="student")
    claims = jwt_handler.decode_and_verify_token(token)

    assert str(claims["sub"]) == "42"
    assert claims["role"] == "student"
    assert "iat" in claims and "exp" in claims
    assert claims["exp"] - claims["iat"] == pytest.approx(3600, abs=2)

    short_token = jwt_handler.create_access_token(
        user_id=7, role="admin", expires_in_seconds=120
    )
    short_claims = jwt_handler.decode_and_verify_token(short_token)
    assert str(short_claims["sub"]) == "7"
    assert short_claims["role"] == "admin"
    assert short_claims["exp"] - short_claims["iat"] == pytest.approx(120, abs=2)


@pytest.mark.parametrize("bad_token", [None, "", "   ", "not.a.jwt", "a.b.c"])
def test_missing_and_malformed_tokens_are_rejected(
    jwt_handler: JWTHandler, bad_token: str | None
) -> None:
    with pytest.raises(AuthenticationError):
        jwt_handler.decode_and_verify_token(bad_token)


def test_expired_token_is_rejected(jwt_handler: JWTHandler) -> None:
    now = datetime.now(timezone.utc)
    expired_payload = {
        "sub": "1",
        "role": "student",
        "iat": int((now - timedelta(hours=2)).timestamp()),
        "exp": int((now - timedelta(minutes=5)).timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload, TEST_JWT_SECRET, algorithm="HS256"
    )
    with pytest.raises(AuthenticationError):
        jwt_handler.decode_and_verify_token(expired_token)


def test_tampered_and_wrong_secret_tokens_are_rejected(
    jwt_handler: JWTHandler,
) -> None:
    valid_token = jwt_handler.create_access_token(user_id=5, role="student")
    header, payload, sig = valid_token.split(".")
    flipped_sig = ("A" if sig[0] != "A" else "B") + sig[1:]
    tampered_token = f"{header}.{payload}.{flipped_sig}"

    with pytest.raises(AuthenticationError):
        jwt_handler.decode_and_verify_token(tampered_token)

    wrong_handler = JWTHandler(secret="completely-different-test-secret-key-999")
    forged_token = wrong_handler.create_access_token(user_id=5, role="admin")
    with pytest.raises(AuthenticationError):
        jwt_handler.decode_and_verify_token(forged_token)

    now = datetime.now(timezone.utc)
    wrong_alg_token = jwt.encode(
        {
            "sub": "5",
            "role": "student",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        TEST_JWT_SECRET,
        algorithm="HS512",
    )
    with pytest.raises(AuthenticationError):
        jwt_handler.decode_and_verify_token(wrong_alg_token)


def test_logout_notice_returns_metadata_dict() -> None:
    notice = auth_service.logout_notice()
    assert isinstance(notice, dict)
    assert len(notice) >= 1
