"""
FastAPI 应用入口
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cook_tool.routers import chat, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 Application starting up...")
    yield
    # 关闭时执行
    print("👋 Application shutting down...")


# 创建 FastAPI 应用实例
app = FastAPI(
    title="Cook Tool API",
    description="Cook Tool backend API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Alternative dev port
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 根路径（欢迎页面）
@app.get("/")
async def welcome():
    """欢迎页面"""
    return {
        "message": "Welcome to Cook Tool API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health",
    }


# 注册路由
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(chat.router, prefix="/api", tags=["chat"])

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "cook_tool.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
