"""聊天与会话管理接口"""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from cook_tool.services.langchain_service import LangchainService
from cook_tool.services.session_service import SessionService

router = APIRouter()

# 单例 service
langchain_service = LangchainService()
session_service = SessionService()


class SessionCreate(BaseModel):
    title: str | None = Field(default=None, description="会话标题（可选）")


class SessionUpdate(BaseModel):
    title: str = Field(..., description="新标题")


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    question: str = Field(..., description="用户提问")
    image_base64: str = Field(default="", description="图片 base64（可选）")


def _sse(payload: dict) -> str:
    """格式化 SSE 消息"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ==================== 会话管理 ====================

@router.post("/sessions")
def create_session(body: SessionCreate):
    """创建新会话"""
    session = session_service.create_new_session(title=body.title)
    return session


@router.get("/sessions")
def list_sessions(limit: int = 50, offset: int = 0):
    """获取会话列表"""
    sessions = session_service.query_session_list(limit=limit, offset=offset)
    return {"sessions": sessions}


@router.get("/sessions/{session_id}")
def get_session(session_id: str):
    """获取单个会话信息"""
    session = session_service.get_session_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    return session


@router.put("/sessions/{session_id}")
def update_session(session_id: str, body: SessionUpdate):
    """更新会话标题"""
    success = session_service.update_session_title(session_id, body.title)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"success": True, "message": "标题已更新"}


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    """删除会话"""
    success = session_service.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"success": True, "message": "会话已删除"}


@router.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    """获取会话的历史消息"""
    # 检查会话是否存在
    session = session_service.get_session_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    messages = session_service.query_message_of_session(session_id)
    return {"messages": messages}


# ==================== 聊天功能 ====================

@router.post("/chat/stream")
def chat_stream(body: ChatRequest):
    """流式聊天，SSE 返回"""
    # 检查会话是否存在
    session = session_service.get_session_by_id(body.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    def event_generator():
        try:
            # 调用同步的流式方法
            for text in langchain_service.chat_message_stream(
                body.session_id,
                body.question,
                body.image_base64,
            ):
                yield _sse({"type": "text", "text": text})
            
            # 更新会话最后活动时间
            session_service.update_session_timestamp(body.session_id)
            
            # 如果会话标题是默认的，用第一个问题更新标题
            if session["title"] == "新会话":
                # 截取问题前30个字符作为标题
                title = body.question[:30]
                session_service.update_session_title(body.session_id, title)
            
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
    # 检查会话是否存在
    session = session_service.get_session_by_id(body.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    result = langchain_service.chat_message(
        body.session_id,
        body.question,
        body.image_base64,
    )
    
    # 更新会话最后活动时间
    session_service.update_session_timestamp(body.session_id)
    
    # 如果会话标题是默认的，用第一个问题更新标题
    if session["title"] == "新会话":
        title = body.question[:30]
        session_service.update_session_title(body.session_id, title)
    
    return {"answer": result}
