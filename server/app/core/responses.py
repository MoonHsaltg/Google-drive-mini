# Phụ trách: TV1 (nền tảng và bảo mật)
# Quy ước chung cho cả nhóm: mọi API trả về JSON dạng
#   thành công: {"ok": true,  "data": ...}
#   thất bại:   {"ok": false, "error": "thông báo lỗi"}
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


def ok(data=None) -> dict:
    return {"ok": True, "data": data}


async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"ok": False, "error": exc.detail},
    )
