"""
健康检查和基础路由
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "cook-tool"}


@router.get("/ping")
async def ping():
    """Ping 检查"""
    return {"message": "pong"}
