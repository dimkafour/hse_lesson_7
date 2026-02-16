from fastapi import Depends
from services.auth import AuthService
from services.users import UserService
from typing import Annotated

def auth_service() -> AuthService:
    return AuthService()

def user_service() -> UserService:
    return UserService()

AuthServiceDepend = Annotated[AuthService, Depends(auth_service)]
UserServiceDepend = Annotated[UserService, Depends(user_service)]
