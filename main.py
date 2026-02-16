from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from routers.users import router as user_router, root_router
import uvicorn
from errors import UnauthorizedError, AuthorizedError
from http import HTTPStatus


app = FastAPI()


@app.get("/")
async def root():
    return {'message': 'Hello World'}

app.include_router(user_router, prefix='/users')
app.include_router(root_router)


@app.exception_handler(UnauthorizedError)
async def unauthorized_error_handler(request: Request, _: UnauthorizedError):
    return JSONResponse(
        status_code=HTTPStatus.UNAUTHORIZED,
        content={"message": f"Пользователь не авторизован"},
    )

@app.exception_handler(AuthorizedError)
async def authorized_error_handler(request: Request, _: AuthorizedError):
    return JSONResponse(
        status_code=HTTPStatus.BAD_REQUEST,
        content={"message": f"Пароль и логин неверны"},
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)