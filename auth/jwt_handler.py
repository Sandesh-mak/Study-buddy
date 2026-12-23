"""HS256 JSON Web Token issuance and validation (FR-09)."""

from __future__ import annotations

import time
from typing import Any

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from utils.config import load_settings
from utils.exceptions import AuthenticationError, ConfigurationError

SUPPORTED_ALGORITHMS = {"HS256", "HS384", "HS512"}
VALID_ROLES = {"student", "admin"}


class JWTHandler:
    """Creates and strictly validates signed JWT access tokens."""

    def __init__(
        self,
        secret: str | None = None,
        algorithm: str = "HS256",
        expiry_minutes: int = 60,
    ) -> None:
        if not secret or not secret.strip():
            raise ConfigurationError(
                "JWT_SECRET is required. Set it in .env or CI environment."
            )
        alg = algorithm.strip().upper()
        if alg not in SUPPORTED_ALGORITHMS:
            raise ConfigurationError(
                f"Unsupported JWT algorithm '{algorithm}'. Use HS256, HS384, or HS512."
            )
        if not isinstance(expiry_minutes, int) or expiry_minutes <= 0:
            raise ConfigurationError("expiry_minutes must be a positive integer.")

        self._secret = secret
        self.algorithm = alg
        self.expiry_minutes = expiry_minutes

    @classmethod
    def from_settings(cls) -> JWTHandler:
        """Instantiate JWTHandler from environment-loaded application Settings."""
        settings = load_settings()
        return cls(
            secret=settings.require_jwt_secret(),
            algorithm=settings.jwt_algorithm,
            expiry_minutes=settings.jwt_expiry_minutes,
        )

    def create_access_token(
        self,
        user_id: int,
        role: str,
        *,
        expires_in_seconds: int | None = None,
    ) -> str:
        """Issue a signed JWT with sub, role, iat, and exp claims."""
        if not isinstance(user_id, int) or user_id <= 0:
            raise AuthenticationError("Invalid user identifier for token issuance.")
        norm_role = role.strip().lower()
        if norm_role not in VALID_ROLES:
            raise AuthenticationError("Invalid user role for token issuance.")

        now = int(time.time())
        ttl = (
            int(expires_in_seconds)
            if expires_in_seconds is not None
            else self.expiry_minutes * 60
        )
        payload: dict[str, Any] = {
            "sub": str(user_id),
            "role": norm_role,
            "iat": now,
            "exp": now + ttl,
        }
        token = jwt.encode(payload, self._secret, algorithm=self.algorithm)
        return token if isinstance(token, str) else token.decode("utf-8")

    def decode_and_verify_token(self, token: str | None) -> dict[str, Any]:
        """Verify JWT signature, expiry, and required claims; return decoded dict."""
        if not isinstance(token, str) or not token.strip():
            raise AuthenticationError("Authentication token is missing.")

        raw = token.strip()
        try:
            payload = jwt.decode(
                raw,
                self._secret,
                algorithms=[self.algorithm],
                options={"require": ["sub", "role", "iat", "exp"]},
            )
        except ExpiredSignatureError as exc:
            raise AuthenticationError("Session expired. Please log in again.") from exc
        except InvalidTokenError as exc:
            raise AuthenticationError("Invalid authentication token.") from exc

        try:
            user_id = int(payload["sub"])
            if user_id <= 0:
                raise ValueError
        except (ValueError, TypeError) as exc:
            raise AuthenticationError("Invalid token subject claim.") from exc

        role = str(payload.get("role", "")).strip().lower()
        if role not in VALID_ROLES:
            raise AuthenticationError("Invalid token role claim.")

        return {
            "sub": str(user_id),
            "user_id": user_id,
            "role": role,
            "iat": int(payload["iat"]),
            "exp": int(payload["exp"]),
        }
