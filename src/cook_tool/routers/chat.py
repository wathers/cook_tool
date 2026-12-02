"""聊天与会话管理接口"""

import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from cook_tool.services.langchain_service import LangchainService

router = APIRouter()

# 单例 service
service = LangchainService()


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    question: str = Field(..., description="用户提问")
    image_base64: str = Field(default="", description="图片 base64（可选）")


def _sse(payload: dict) -> str:
    """格式化 SSE 消息"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
def chat_stream(body: ChatRequest):
    """流式聊天，SSE 返回"""
    
    def event_generator():
        try:
            # 调用同步的流式方法
            for text in service.chat_message_stream(
                body.session_id,
                body.question,
                body.image_base64,
            ):
                yield _sse({"type": "text", "text": text})
            
            # 完成标记
            yield _sse({"type": "done"})
            
        except Exception as exc:
            # 错误处理
            yield _sse({"type": "error", "message": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat")
def chat(body: ChatRequest):
    """非流式聊天（一次性返回完整结果）"""
    result = service.chat_message(
        body.session_id,
        body.question,
        body.image_base64,
    )
    return {"answer": result}


@router.get("/sessions")
def list_sessions():
    """获取所有会话列表"""
    # TODO: 实现会话列表获取
    return {"sessions": []}


@router.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    """获取会话的历史消息"""
    # TODO: 实现消息历史获取
    return {"messages": []}
