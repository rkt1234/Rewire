"""Every controller's router is registered here, under api_router (/api/v1)."""

from fastapi import APIRouter

from app.controllers.profile_controller import profile_router
from app.controllers.signup_controller import signup_router
from app.core.config import settings

api_router = APIRouter(prefix=settings.API_V1_PREFIX)

api_router.include_router(signup_router)
api_router.include_router(profile_router)
