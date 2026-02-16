from typing import Annotated
from fastapi import APIRouter, HTTPException, status, Response, Request, Depends, Header, Cookie
from fastapi.responses import JSONResponse
from typing import Sequence, Mapping
from pydantic import BaseModel
from models.users import UserModel
from dependencies import AuthServiceDepend, UserServiceDepend
from errors import UserNotFoundError
from middlewary.auth import auth


class CreateUserInDto(BaseModel):
    name: str
    password: str
    email: str


class LoginUserInDto(BaseModel):
    login: str
    password: str



router = APIRouter()
root_router = APIRouter()


@router.get('/', status_code=status.HTTP_200_OK)
async def get_many(user_service: UserServiceDepend) -> Sequence[UserModel]:
    return await user_service.get_many()


@router.post('/', status_code=status.HTTP_201_CREATED)
async def register(data: CreateUserInDto, user_service: UserServiceDepend) -> UserModel:
    return await user_service.register(dict(data))


@router.get('/{raw_user_id}')
async def get(raw_user_id: int, user_service: UserServiceDepend) -> UserModel:
    try:
        return await user_service.get(raw_user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {raw_user_id} не найден',
        )

@router.get('/current/')
async def get_current(current_user_id: Annotated[int, Depends(auth)], user_service: UserServiceDepend) -> UserModel:
    try:
        return await user_service.get(current_user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {current_user_id} не найден',
        )


@router.patch('/deactivate/{user_id}')
async def deactivate(user_id: int, _: Annotated[int, Depends(auth)], user_service: UserServiceDepend) -> UserModel:
    return await user_service.deactivate(user_id)


@router.delete('/{user_id}')
async def delete(user_id: int, request: Request, _: Annotated[int, Depends(auth)], user_service: UserServiceDepend) -> UserModel:
    try:
        return await user_service.delete(user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {user_id} не найден',
        )


@root_router.post('/login')
async def login(
    dto: LoginUserInDto,
    response: Response,
    auth_service: AuthServiceDepend,
) -> None:
    try:
        user_token, refresh_token = await auth_service.login(dto.login, dto.password)

        response.headers.append('x-refresh-token', refresh_token)
        response.set_cookie(
            key="x-user-token",
            value=user_token,
            secure=True,
        )
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Логин или пароль не верны',
        )


@root_router.post('/refresh_token')
async def refresh_token(
    request: Request,
    response: Response,
    auth_service: AuthServiceDepend,
) -> None:
    refresh_token = request.headers.get('x-refresh-token')

    if not refresh_token:
        return ValueError('Токен перезагрузки пуст')

    user_token, refresh_token = await auth_service.refresh_token(refresh_token)

    response.headers.append('x-refresh-token', refresh_token)
    response.set_cookie(
        key="x-user-token",
        value=user_token,
        secure=True,
    )
