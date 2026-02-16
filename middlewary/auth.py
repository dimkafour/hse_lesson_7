from fastapi import Request
from dependencies import AuthServiceDepend


async def auth(request: Request, auth_service: AuthServiceDepend):
    x_user_token = request.cookies.get('x-user-token')
    return await auth_service.verify(x_user_token)
