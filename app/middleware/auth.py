from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token


class AuthMiddleware(BaseHTTPMiddleware):
    """Validates the `Authorization: Bearer <jwt>` header on every request.

    It never blocks a request itself. It stores the result on request.state:
      - token_payload: the decoded JWT payload if the token is valid, else None
      - auth_error:    why the token was rejected (missing / invalid / expired), else None

    Protected routes use `Depends(get_token_payload)` from app/utils/auth_deps.py, which returns the
    payload or raises 401. Public routes (e.g. signup) ignore it, so a stale
    token sent by a client never blocks them.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.token_payload = None
        request.state.auth_error = None

        header = request.headers.get("Authorization")
        if not header:
            request.state.auth_error = "Not authenticated"
        else:
            scheme, _, token = header.partition(" ")
            if scheme.lower() != "bearer" or not token.strip():
                request.state.auth_error = "Invalid authorization header"
            else:
                try:
                    request.state.token_payload = decode_access_token(token.strip())
                except UnauthorizedError as exc:
                    request.state.auth_error = exc.message

        return await call_next(request)
