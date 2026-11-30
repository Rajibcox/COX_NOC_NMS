"""
FastAPI router for authentication (T1.4): POST /auth/login, POST /auth/logout, GET /auth/me.

``build_auth_router`` takes the session factory and settings explicitly so the router
has no hidden globals and is easy to test. ``get_current_user`` is the dependency
other routers should use to require a logged-in user.

The client IP is taken from the TCP peer only. X-Forwarded-For is deliberately not
trusted here; add trusted-proxy handling in middleware if the app is ever put
behind a reverse proxy.
"""

from __future__ import annotations

from datetime import datetime
from typing import AsyncIterator, Callable, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.auth import (
    MAX_PASSWORD_LENGTH,
    AuthError,
    AuthSettings,
    authenticate,
    logout,
    verify_token,
)
from core.orm import User

_bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class MeResponse(BaseModel):
    id: str
    username: str
    role: str
    organization_id: Optional[str]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def build_auth_router(
    session_factory: async_sessionmaker[AsyncSession], settings: AuthSettings
) -> tuple[APIRouter, Callable]:
    """Return ``(router, get_current_user)``."""

    async def get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def get_current_user(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
        session: AsyncSession = Depends(get_session),
    ) -> User:
        if credentials is None:
            raise _unauthorized("Not authenticated")
        try:
            return await verify_token(session, settings, credentials.credentials)
        except AuthError as exc:
            raise _unauthorized(str(exc)) from exc

    router = APIRouter(prefix="/auth", tags=["auth"])

    @router.post("/login", response_model=TokenResponse)
    async def login(
        body: LoginRequest, request: Request, session: AsyncSession = Depends(get_session)
    ) -> TokenResponse:
        ip = request.client.host if request.client else None
        try:
            result = await authenticate(session, settings, body.username, body.password, ip=ip)
        except AuthError as exc:
            raise _unauthorized(str(exc)) from exc
        return TokenResponse(access_token=result.access_token, expires_at=result.expires_at)

    @router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
    async def do_logout(
        request: Request,
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
        session: AsyncSession = Depends(get_session),
    ) -> Response:
        if credentials is None:
            raise _unauthorized("Not authenticated")
        ip = request.client.host if request.client else None
        try:
            await logout(session, settings, credentials.credentials, ip=ip)
        except AuthError as exc:
            raise _unauthorized(str(exc)) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.get("/me", response_model=MeResponse)
    async def me(user: User = Depends(get_current_user)) -> MeResponse:
        return MeResponse(
            id=user.id,
            username=user.username,
            role=user.role,
            organization_id=user.organization_id,
        )

    return router, get_current_user
