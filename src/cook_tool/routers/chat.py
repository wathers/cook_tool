"""聊天与会话管理接口"""

import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from cook_tool.services.langchain_service import LangChainService

router = APIRouter()

# 模块级单例，进程内复用同一个 agent 与数据库连接
service = LangChainService()


class SessionCreate(BaseModel):
    title: str | None = None


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    question: str = Field(..., description="用户提问")
    image_base64: str | None = Field(default=None, description="图片 base64（不含 data: 前缀）")
    image_mime: str = Field(default="image/jpeg", description="图片 MIME 类型")


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/sessions")
async def create_session(body: SessionCreate):
    """新增会话，返回新的 session_id"""
    return await service.create_session(body.title)


@router.get("/sessions")
async def list_sessions():
    """会话列表"""
    return {"sessions": await service.list_sessions()}


@router.get("/sessions/{session_id}/messages")
async def get_messages(session_id: str):
    """查询某个会话的历史消息"""
    messages = await service.get_session_messages(session_id)
    return {"messages": messages}


@router.post("/chat/stream")
async def chat_stream(body: ChatRequest):
    """流式聊天，SSE 返回"""
    async def event_generator():
        try:
            # 首条消息时用提问更新会话标题
            await service.ensure_session_title(body.session_id, body.question)

            async for text in service.chat_message_stream(
                body.session_id,
                body.question,
                body.image_base64,
                body.image_mime,
            ):
                yield _sse({"type": "text", "text": text})
            yield _sse({"type": "done"})
        except Exception as exc:  # noqa: BLE001 - 需要把错误返回给前端展示
            yield _sse({"type": "error", "message": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
