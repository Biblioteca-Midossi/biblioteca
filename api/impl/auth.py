"""Auth endpoints implemented on top of the generated BaseAuthApi."""

from datetime import UTC, datetime, timedelta
from typing import cast

import bcrypt
from biblioteca_api.apis.auth_api_base import BaseAuthApi
from biblioteca_api.models.login_request import LoginRequest
from biblioteca_api.models.message_response import MessageResponse
from biblioteca_api.models.register_request import RegisterRequest
from fastapi import HTTPException, Response
from fastapi.responses import JSONResponse
from starlette.requests import Request

from api.auth import auth
from api.auth.helpers import (
    check_user_exists,
    create_user,
    fetch_user_for_login,
    fetch_user_permissions,
    generate_refresh_token,
    hash_token,
)
from api.impl._security import get_active_request
from api.lib.database import PSQLDatabase
from api.lib.logger import log
from api.models.rows import UserRefreshInfoRow, UserSessionRow


def _active_request() -> Request:
    request = get_active_request()
    if request is None:
        raise HTTPException(status_code=500, detail="Request context non disponibile")
    return request


def _message_response(message: str, status_code: int = 200) -> JSONResponse:
    return JSONResponse(
        MessageResponse(message=message).model_dump(by_alias=True),
        status_code,
    )


class AuthImpl(BaseAuthApi):
    async def register(self, register_request: RegisterRequest) -> MessageResponse:
        try:
            if await check_user_exists(
                register_request.username,
                register_request.email,
            ):
                raise HTTPException(status_code=400, detail="Username o email già in uso")

            hashed = bcrypt.hashpw(
                register_request.password.encode(),
                bcrypt.gensalt(),
            ).decode()
            await create_user(register_request, hashed)
            return cast(
                MessageResponse,
                JSONResponse(
                    MessageResponse(message="Registrazione avvenuta con successo").model_dump(
                        by_alias=True
                    ),
                    201,
                ),
            )
        except HTTPException:
            raise
        except Exception as e:
            log.error(f"Errore durante la registrazione: {e}")
            raise HTTPException(status_code=500, detail="Internal server error") from e

    async def login(self, login_request: LoginRequest) -> MessageResponse:
        try:
            row = await fetch_user_for_login(login_request.login)
            if not row or not bcrypt.checkpw(
                login_request.password.encode(),
                row.password.encode(),
            ):
                raise HTTPException(status_code=401, detail="Credenziali non valide")

            uid = str(row.id)
            permissions = await fetch_user_permissions(row.id)

            extra = {
                "role_id": row.role_id,
                "role_name": row.role_name,
                "permissions": permissions,
                "istituto": row.istituto,
            }

            access_token = auth.create_access_token(uid=uid, data=extra)

            # Generate refresh token and store it in the sessions table
            refresh_token_str = generate_refresh_token()
            token_hash = hash_token(refresh_token_str)
            expires_at = datetime.now(UTC) + timedelta(seconds=auth.refresh_max_age())

            async with PSQLDatabase() as db:
                await db.execute(
                    "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
                    (row.id, token_hash, expires_at),
                )
                # Update last_login
                await db.execute("UPDATE utenti SET last_login = NOW() WHERE id = %s", (row.id,))
                await db.commit()

            resp = _message_response("Login effettuato con successo")
            auth.set_access_cookies(access_token, resp, max_age=auth.access_max_age())
            auth.set_refresh_cookies(refresh_token_str, resp, max_age=auth.refresh_max_age())
            return cast(MessageResponse, resp)
        except HTTPException:
            raise
        except Exception as e:
            log.error(f"Errore durante il login: {e}")
            raise HTTPException(status_code=500, detail="Internal server error") from e

    async def refresh(self) -> MessageResponse:
        try:
            request = _active_request()
            refresh_token = request.cookies.get("refresh_token")
            if not refresh_token:
                raise HTTPException(status_code=401, detail="Refresh token mancante")

            token_hash = hash_token(refresh_token)

            async with PSQLDatabase() as db:
                session = await db.fetchone_as(
                    UserSessionRow,
                    "SELECT user_id, revoked, expires_at FROM sessions WHERE token_hash = %s",
                    (token_hash,),
                )
                if not session:
                    raise HTTPException(status_code=401, detail="Refresh token non valido")

                user_id = session.user_id

                if session.revoked or session.expires_at < datetime.now(UTC):
                    raise HTTPException(
                        status_code=401,
                        detail="Refresh token non valido o scaduto",
                    )

                # Rotate: revoke old session
                await db.execute(
                    "UPDATE sessions SET revoked = TRUE WHERE token_hash = %s",
                    (token_hash,),
                )

                # Create new refresh token
                new_refresh = generate_refresh_token()
                new_hash = hash_token(new_refresh)
                new_expires = datetime.now(UTC) + timedelta(seconds=auth.refresh_max_age())
                await db.execute(
                    "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
                    (user_id, new_hash, new_expires),
                )
                await db.commit()

            # Fetch user info for the new access token
            permissions = await fetch_user_permissions(user_id)

            async with PSQLDatabase() as db:
                user_row = await db.fetchone_as(
                    UserRefreshInfoRow,
                    """
                    SELECT u.role_id, r.name AS role_name, u.istituto
                    FROM utenti u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.id = %s
                    """,
                    (user_id,),
                )
                if not user_row:
                    raise HTTPException(status_code=401, detail="Utente non trovato")

                role_id = user_row.role_id
                role_name = user_row.role_name
                istituto = user_row.istituto

            extra = {
                "role_id": role_id,
                "role_name": role_name,
                "permissions": permissions,
                "istituto": istituto,
            }
            new_access = auth.create_access_token(uid=str(user_id), data=extra)

            resp = _message_response("Token aggiornato con successo")
            auth.set_access_cookies(new_access, resp, max_age=auth.access_max_age())
            auth.set_refresh_cookies(new_refresh, resp, max_age=auth.refresh_max_age())
            return cast(MessageResponse, resp)
        except HTTPException:
            raise
        except Exception as e:
            log.error(f"Errore durante il refresh del token: {e}")
            raise HTTPException(status_code=401, detail="Refresh token non valido") from e

    async def logout(self) -> MessageResponse:
        request = _active_request()
        response = Response()
        refresh_token = request.cookies.get("refresh_token")
        if refresh_token:
            token_hash = hash_token(refresh_token)
            async with PSQLDatabase() as db:
                await db.execute(
                    "UPDATE sessions SET revoked = TRUE WHERE token_hash = %s",
                    (token_hash,),
                )
                await db.commit()
        auth.unset_cookies(response)
        return MessageResponse(message="Logout effettuato con successo")
