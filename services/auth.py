from dataclasses import dataclass
from models.users import UserModel
from typing import Mapping
from typing import Sequence
from typing import Any
from repositories.users import UserRepository
from errors import UserNotFoundError, UnauthorizedError, AuthorizedError
import jwt
from datetime import datetime, timedelta
from repositories.auth import AuthRepository
from contextlib import suppress



@dataclass(frozen=True)
class AuthService:
    user_repo: UserRepository = UserRepository()
    auth_repo: AuthRepository = AuthRepository()

    _SECRET = 'secret_for_token'
    _USER_TOKEN_TTL = timedelta(days=1)
    _REFRESH_USER_TOKEN_TTL = timedelta(days=2)

    async def login(self, login: str, password: str) -> tuple[str, str]:
        try:
            user = await self.user_repo.get_by_login_and_password(login, password)

            if not user.is_active:
                raise AuthorizedError()

            user_token = self._build_user_token(user)
            user_refresh_token = self._build_refresh_token(user)

            await self.auth_repo.update_refresh_token(
                user_id=user.id,
                new_refresh_token=user_refresh_token,
                ttl=self._REFRESH_USER_TOKEN_TTL,
            )

            return user_token, user_refresh_token
        except UserNotFoundError:
            raise AuthorizedError()

    async def refresh_token(self, old_refresh_token: str) -> tuple[str, str]:
        user_id = await self.auth_repo.get_user_id_by_refresh_token(old_refresh_token)

        if not user_id:
            raise AuthorizedError()
        
        user = await self.user_repo.get(user_id)

        if not user.is_active:
            raise AuthorizedError()

        user_token = self._build_user_token(user)
        user_refresh_token = self._build_refresh_token(user)

        await self.auth_repo.update_refresh_token(
            user_id=user.id,
            new_refresh_token=user_refresh_token,
            ttl=self._REFRESH_USER_TOKEN_TTL,
            old_refresh_token=old_refresh_token,
        )

        return user_token, user_refresh_token

    async def verify(self, user_token: str) -> int:
        user_payload = {}
        
        with suppress(Exception):
            user_payload = self._parse_token(user_token)
        
        if raw_expired_at := user_payload.get('expired_at', None):
            if datetime.fromisoformat(raw_expired_at) < datetime.now():
                raise UnauthorizedError()
        
        if user_id := user_payload.get('user_id', None):
            return user_id
        
        raise UnauthorizedError()

    def _build_refresh_token(self, user: UserModel) -> str:
        refresh_payload = dict(
            user_id=user.id,
            expired_at=(datetime.now() + self._REFRESH_USER_TOKEN_TTL).isoformat(),
        )
        return self._build_token(refresh_payload)
    
    def _build_user_token(self, user: UserModel) -> str:
        user_payload = dict(
            user_id=user.id,
            expired_at=(datetime.now() + self._USER_TOKEN_TTL).isoformat(),
        )
        return self._build_token(user_payload)

    def _build_token(self, payload: Mapping[str, Any]) -> str:
        return jwt.encode(
            payload=payload,
            key=self._SECRET,
            algorithm='HS256',
        )

    def _parse_token(self, token: str) -> Mapping[str, Any]:
        return jwt.decode(
            jwt=token,
            key=self._SECRET,
            algorithms=['HS256'],
        )
