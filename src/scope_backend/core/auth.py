from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from scope_backend.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)
_PERMITTED_ROLES = frozenset({"patient", "clinician", "researcher", "admin"})


@dataclass(frozen=True, slots=True)
class Principal:
    subject: str
    role: str


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_principal(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Principal:
    if credentials is None:
        raise _unauthorized("Authentication is required.")

    secret = settings.jwt_secret.get_secret_value()
    if len(secret) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured.",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={
                "require": ["exp", "iat", "sub", "iss", "aud"],
                "verify_signature": True,
            },
            leeway=30,
        )
    except InvalidTokenError as exc:
        raise _unauthorized("The access token is invalid or expired.") from exc

    subject = payload.get("sub")
    role = payload.get("role", "patient")
    if not isinstance(subject, str) or not subject or len(subject) > 128:
        raise _unauthorized("The access token does not contain a valid subject.")
    if not isinstance(role, str) or role not in _PERMITTED_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The account role is not permitted.",
        )

    expiry = payload.get("exp")
    issued_at = payload.get("iat")
    if (
        not isinstance(expiry, (int, float))
        or not isinstance(issued_at, (int, float))
        or isinstance(expiry, bool)
        or isinstance(issued_at, bool)
        or expiry <= issued_at
        or expiry - issued_at > settings.jwt_max_lifetime_seconds
    ):
        raise _unauthorized("The access token lifetime is outside the permitted range.")

    return Principal(subject=subject, role=role)
