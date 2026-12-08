from appwrite.exception import AppwriteException
from appwrite.services.tables_db import TablesDB
from fastapi import APIRouter, Depends

from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.user_repo import UserRepo
from app.schemas.common_schema import ErrorResponse, MessageResponse
from app.schemas.profile_schema import ProfileResponse, ProfileUpdateRequest
from app.utils.auth_deps import get_token_payload
from app.utils.database import get_db

profile_router = APIRouter(prefix="/profile", tags=["profile"])

_errors = {401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}}


@profile_router.get("", response_model=ProfileResponse, responses=_errors)
async def get_profile(
    db: TablesDB = Depends(get_db),
    auth_data: dict = Depends(get_token_payload),
):
    user = await UserRepo.get_user_by_id(db, auth_data["sub"])
    if user is None:
        raise NotFoundError("User not found")
    return user


@profile_router.patch(
    "", response_model=ProfileResponse, responses={**_errors, 409: {"model": ErrorResponse}}
)
async def update_profile(
    data: ProfileUpdateRequest,
    db: TablesDB = Depends(get_db),
    auth_data: dict = Depends(get_token_payload),
):
    user_id = auth_data["sub"]
    changes = data.model_dump(exclude_unset=True, exclude_none=True)

    if "email" in changes:
        existing = await UserRepo.get_user_by_email(db, changes["email"])
        if existing and existing.id != user_id:
            raise ConflictError("An account with this email already exists")

    if not changes:
        user = await UserRepo.get_user_by_id(db, user_id)
    else:
        try:
            user = await UserRepo.update_user(db, user_id, changes)
        except AppwriteException as e:
            if e.code == 409:
                raise ConflictError("An account with this email already exists") from e
            raise e

    if user is None:
        raise NotFoundError("User not found")
    return user


@profile_router.delete("", response_model=MessageResponse, responses=_errors)
async def delete_profile(
    db: TablesDB = Depends(get_db),
    auth_data: dict = Depends(get_token_payload),
):
    deleted = await UserRepo.delete_user(db, auth_data["sub"])
    if not deleted:
        raise NotFoundError("User not found")
    return MessageResponse(message="Profile deleted")
