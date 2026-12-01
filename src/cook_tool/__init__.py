from cook_tool.main import app


def main() -> None:
    """启动 FastAPI 服务器"""
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


__all__ = ["app", "main"]
