from typing import Any, Mapping, Generator
import pytest
from fastapi.testclient import TestClient
from main import app
from http import HTTPStatus
from uuid import uuid4
from services.auth import AuthService
from models.users import UserModel


@pytest.fixture
def app_client() -> Generator[TestClient, None, None]:
    return TestClient(app)


@pytest.fixture
def auth_service() -> AuthService:
    return AuthService()


@pytest.fixture(scope='function')
def some_user(
    app_client: TestClient,
    auth_service: AuthService,
    name: str,
    password: str,
) -> Generator[Mapping[str, Any], None, None]:
    create_response = app_client.post('/users', json=dict(
        name=name,
        password=password,
        email=f'{str(uuid4()).lower()}@example.com'
    ))
    created_user = create_response.json()

    assert create_response.status_code == HTTPStatus.CREATED
    yield created_user

    x_user_token = auth_service._build_user_token(UserModel(**created_user))

    deleted_response = app_client.delete(
        f'/users/{created_user["id"]}',
        cookies={
            'x-user-token': x_user_token
        },
    )
    assert deleted_response.status_code == HTTPStatus.OK or deleted_response.status_code == HTTPStatus.NOT_FOUND


@pytest.fixture(scope='function')
def x_user_token(
    some_user: Mapping[str, Any],
    auth_service: AuthService,
):
    try:
        return auth_service._build_user_token(UserModel(**some_user))
    except Exception as exc:
        raise Exception(f'build_user_token failed: {exc}')
