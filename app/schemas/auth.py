from typing import Annotated

from pydantic import EmailStr, Field, SecretStr

from app.schemas.common import Input
from app.schemas.user import UserResponse


class LoginRequest(Input):
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=1, max_length=1024)]


class AuthResponse(UserResponse):
    csrf_token: str
