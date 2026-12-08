from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.profile_schema import ProfileResponse


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(
        default=None, min_length=1, max_length=50, description="Only used for new accounts"
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class SignInResponse(BaseModel):
    message: str
    is_new_user: bool
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds")
    user: ProfileResponse
