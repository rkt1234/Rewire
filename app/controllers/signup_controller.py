from appwrite.exception import AppwriteException
from appwrite.services.tables_db import TablesDB
from fastapi import APIRouter, Depends, Response, status

from app.core import security
from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.models.user import User
from app.repositories.user_repo import UserRepo
from app.schemas.common_schema import ErrorResponse, MessageResponse
from app.schemas.profile_schema import ProfileResponse
from app.schemas.signup_schema import SignInRequest, SignInResponse
from app.utils.auth_deps import get_token_payload
from app.utils.database import get_db

signup_router = APIRouter(prefix="/auth", tags=["auth"])


def _signin_response(user: User, message: str, is_new_user: bool) -> SignInResponse:
    return SignInResponse(
        message=message,
        is_new_user=is_new_user,
        access_token=security.create_access_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=ProfileResponse.model_validate(user),
    )


@signup_router.post(
    "/signin",
    response_model=SignInResponse,
    status_code=status.HTTP_200_OK,
    responses={
        201: {"model": SignInResponse, "description": "New account created and signed in"},
        401: {"model": ErrorResponse, "description": "Wrong password or account disabled"},
    },
    summary="Sign in, or create the account if the email is new",
)
async def signin(data: SignInRequest, response: Response, db: TablesDB = Depends(get_db)):
    user = await UserRepo.get_user_by_email(db, data.email)

    # Existing user: check the password and sign in (200).
    if user is not None:
        if not security.verify_password(data.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("Account is disabled")
        response.status_code = status.HTTP_200_OK
        return _signin_response(user, "Signed in successfully", is_new_user=False)

    # New email: create the account and sign in (201).
    try:
        user = await UserRepo.create_user(
            db,
            {
                "email": data.email,
                "hashed_password": security.hash_password(data.password),
                "display_name": data.display_name,
                "is_active": True,
                "email_verified": False,
            },
        )
    except AppwriteException as e:
        if e.code != 409:
            raise e
        # Someone created this email at the same moment (unique index): treat as existing user.
        user = await UserRepo.get_user_by_email(db, data.email)
        if user is None or not security.verify_password(data.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password") from e
        response.status_code = status.HTTP_200_OK
        return _signin_response(user, "Signed in successfully", is_new_user=False)

    response.status_code = status.HTTP_201_CREATED
    return _signin_response(user, "Account created successfully", is_new_user=True)


@signup_router.post(
    "/signout", response_model=MessageResponse, responses={401: {"model": ErrorResponse}}
)
async def signout(auth_data: dict = Depends(get_token_payload)):
    # JWTs are stateless: the client signs out by deleting its token.
    # The token itself stays valid until it expires (ACCESS_TOKEN_EXPIRE_MINUTES).
    return MessageResponse(message="Signed out successfully")
