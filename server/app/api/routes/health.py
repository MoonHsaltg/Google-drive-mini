# Giữ nguyên từ khung PiCan: kiểm tra server còn sống.
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
