from typing import Any, Mapping
import pytest
from fastapi.testclient import TestClient
from http import HTTPStatus
from services.auth import AuthService
from random import randint
from datetime import datetime
from uuid import uuid4
from errors import UserNotFoundError

PASSWORD = 'qwerty'


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
async def test_login_user(
    app_client: TestClient,
    auth_service: AuthService,
    some_user: Mapping[str, Any]
):
    login_response = app_client.post(f'/login', json=dict(
        login=some_user['email'],
        password=PASSWORD,
    ))
    assert login_response.status_code == HTTPStatus.OK

    user_token = login_response.cookies.get('x-user-token')
    assert (await auth_service.verify(user_token)) == some_user['id']


@pytest.mark.integration
async def test_that_login_defended_from_sql_injection(
    app_client: TestClient,
):

    response = app_client.post(f'/login', json=dict(
        login=f"' OR TRUE --' ",
        password=f"' OR TRUE -- ",
    ))
    assert response.status_code == HTTPStatus.BAD_REQUEST
    

@pytest.mark.asyncio
async def test_work_with_user_token(
    auth_service: AuthService,
):
    payload = dict(
        user_id=randint(0, 10000),
        expired_at=datetime.now().isoformat()
    )

    token = auth_service._build_token(payload)
    parsed_payload = auth_service._parse_token(token)

    assert payload == parsed_payload


@pytest.mark.integration
@pytest.mark.asyncio
async def test_wrong_type_token(
    app_client: TestClient
):
    response = app_client.get(f'/users/current/', cookies={
        'x-user-token': str(uuid4()),
    })

    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_expired_token(
    app_client: TestClient,
    auth_service: AuthService,
    some_user: Mapping[str, Any],
):
    token = auth_service._build_token(
        dict(
            user_id=some_user['id'],
            expired_at=datetime.now().isoformat(),
        )
    )
    response = app_client.get(f'/users/current/', cookies={
        'x-user-token': token,
    })

    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
async def test_refresh_token(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    login_response = app_client.post(f'/login', json=dict(
        login=some_user['email'],
        password=PASSWORD,
    ))
    assert login_response.status_code == HTTPStatus.OK

    token = login_response.headers.get('x-refresh-token')
    
    refresh_response = app_client.post(f'/refresh_token', headers={
        'x-refresh-token': token,
    })
    assert refresh_response.status_code == HTTPStatus.OK


@pytest.mark.integration
@pytest.mark.asyncio
async def test_refresh_invalid_token(
    app_client: TestClient,
):
    token = str(uuid4())
    
    refresh_response = app_client.post(f'/refresh_token', headers={
        'x-refresh-token': token,
    })
    assert refresh_response.status_code == HTTPStatus.BAD_REQUEST
