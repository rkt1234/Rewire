"""Auth dependency. The JWT is validated once per request by AuthMiddleware;
this just reads the result.

    @router.get("/something")
    async def something(auth_data: dict = Depends(get_token_payload)):
        user_id = auth_data["sub"]
"""

from fastapi import Depends, Request
from fastapi.security import HTTPBearer

from app.core.exceptions import UnauthorizedError

# Only for the docs: adds the "Authorize" button in /docs. Validation happens in AuthMiddleware.
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access token from /auth/login")


def get_token_payload(request: Request, _=Depends(bearer_scheme)) -> dict:
    """Returns the decoded JWT payload of the request, or raises 401."""
    payload = request.state.token_payload
    if payload is None:
        raise UnauthorizedError(request.state.auth_error or "Not authenticated")
    return payload
