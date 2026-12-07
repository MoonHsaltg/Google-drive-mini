# Phụ trách: TV1 (nền tảng và bảo mật)
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.core import auth
from app.core.config import settings
from app.core.logger import log_action, read_logs
from app.core.responses import ok

router = APIRouter(prefix="/api", tags=["auth"])


class LoginBody(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginBody, response: Response):
    try:
        token, info = auth.login(body.username, body.password)
    except Exception:
        log_action(body.username or "?", "login", "-", "FAIL")
        raise
    response.set_cookie(
        auth.COOKIE_NAME, token,
        httponly=True,          # JavaScript không đọc được cookie -> khó bị đánh cắp
        samesite="lax",
        max_age=settings.session_minutes * 60,
    )
    log_action(info["username"], "login", "-")
    return ok({"username": info["username"], "role": info["role"]})


@router.post("/logout")
def logout(request: Request, response: Response):
    auth.logout(request.cookies.get(auth.COOKIE_NAME))
    response.delete_cookie(auth.COOKIE_NAME)
    return ok()


@router.get("/me")
def me(user: dict = Depends(auth.current_user)):
    return ok({"username": user["username"], "role": user["role"]})


@router.get("/logs")
def logs(limit: int = 200, user: dict = Depends(auth.require_admin)):
    return ok(read_logs(limit))
