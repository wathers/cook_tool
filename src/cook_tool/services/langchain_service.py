import asyncio
import uuid
from datetime import datetime, timezone
from typing import AsyncIterator

import aiosqlite
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from cook_tool.services.llm.base_model_actory import BaseModelFactory
from cook_tool.services.tools.tavily_tools import AnswerInfo, search_context

SYSTEM_PROMPT = """
你是一个做菜的高手，可以回答用户的相关菜谱方面的
如果用户上传了图片，你需要识别图片内容，图片的内容为菜品的原材料，让后根据这些原材料，结合用户的提问，给出相关的菜谱建议
你需要根据菜品来做出推荐，需要根据菜品的原材料来做出推荐，不能推荐与菜品原材料无关的菜谱,
你优先使用搜索工具去搜索内容，如果搜索不到你才根据你自己的知识去回答问题，如果不知道就直接告诉用户，暂时没有找到内容
""".strip()


def _structured_answer(sr) -> str | None:
    """从结构化输出（AnswerInfo 等）提取 answer 文本"""
    if sr is None:
        return None
    if isinstance(sr, str):
        return sr
    answer = getattr(sr, "answer", None)
    if answer:
        return str(answer)
    return str(sr)


def _assistant_answer(msg: AIMessage) -> str | None:
    """从 AIMessage 提取回答文本（结构化输出下答案在 tool_calls.args 里）"""
    for tc in msg.tool_calls or []:
        args = tc.get("args") if isinstance(tc, dict) else getattr(tc, "args", None)
        if isinstance(args, dict) and args.get("answer"):
            return str(args["answer"])
    content = msg.content
    if isinstance(content, str) and content.strip():
        return content
    return None


def _build_human_message(
    question: str, image_base64: str | None, image_mime: str
) -> HumanMessage:
    if image_base64:
        return HumanMessage(
            content=[
                {"type": "text", "text": question},
                {
                    "type": "image",
                    "base64": image_base64,
                    "mime_type": image_mime or "image/jpeg",
                },
            ]
        )
    return HumanMessage(content=question)


class LangChainService:
    def __init__(self) -> None:
        self._model = BaseModelFactory().create_model()
        self._agent = None
        self._checkpoint_conn: aiosqlite.Connection | None = None
        self._sessions_conn: aiosqlite.Connection | None = None
        self._lock = asyncio.Lock()
        self._ready = False

    async def _ensure_ready(self) -> None:
        if self._ready:
            return
        async with self._lock:
            if self._ready:
                return

            # checkpoint 连接 + 会话记忆
            self._checkpoint_conn = await aiosqlite.connect("data/chat_history.db")
            checkpointer = AsyncSqliteSaver(self._checkpoint_conn)
            await checkpointer.setup()

            self._agent = create_agent(
                model=self._model,
                tools=[search_context],
                system_prompt=SYSTEM_PROMPT,
                response_format=ToolStrategy(AnswerInfo),
                checkpointer=checkpointer,
            )

            # 会话元数据表 + 消息表
            self._sessions_conn = await aiosqlite.connect("data/sessions.db")
            await self._sessions_conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            await self._sessions_conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    image TEXT
                )
                """
            )
            await self._sessions_conn.commit()

            self._ready = True

    # ---------- 会话管理 ----------

    async def create_session(self, title: str | None = None) -> dict:
        """新增一个会话，返回会话元数据"""
        await self._ensure_ready()
        session_id = uuid.uuid4().hex
        resolved_title = (title or "").strip() or "新会话"
        created_at = datetime.now(timezone.utc).isoformat()
        await self._sessions_conn.execute(
            "INSERT INTO sessions (id, title, created_at) VALUES (?, ?, ?)",
            (session_id, resolved_title, created_at),
        )
        await self._sessions_conn.commit()
        return {"id": session_id, "title": resolved_title, "created_at": created_at}

    async def list_sessions(self) -> list[dict]:
        """会话列表，按创建时间倒序"""
        await self._ensure_ready()
        cursor = await self._sessions_conn.execute(
            "SELECT id, title, created_at FROM sessions ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        await cursor.close()
        return [{"id": r[0], "title": r[1], "created_at": r[2]} for r in rows]

    async def update_session_title(self, session_id: str, title: str) -> None:
        await self._ensure_ready()
        await self._sessions_conn.execute(
            "UPDATE sessions SET title = ? WHERE id = ?",
            ((title or "").strip() or "新会话", session_id),
        )
        await self._sessions_conn.commit()

    async def ensure_session_title(self, session_id: str, question: str) -> None:
        """会话标题仍为默认时，用首条提问更新标题"""
        await self._ensure_ready()
        cursor = await self._sessions_conn.execute(
            "SELECT title FROM sessions WHERE id = ?", (session_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        if row and (not row[0] or row[0] == "新会话"):
            title = question.strip().replace("\n", " ")[:30] or "新会话"
            await self.update_session_title(session_id, title)

    async def _save_message(
        self, session_id: str, role: str, content: str, image: str | None
    ) -> None:
        await self._sessions_conn.execute(
            "INSERT INTO messages (session_id, role, content, image) VALUES (?, ?, ?, ?)",
            (session_id, role, content, image),
        )
        await self._sessions_conn.commit()

    async def get_session_messages(self, session_id: str) -> list[dict]:
        """根据 session 查询历史消息内容"""
        await self._ensure_ready()
        cursor = await self._sessions_conn.execute(
            "SELECT role, content, image FROM messages WHERE session_id = ? ORDER BY id",
            (session_id,),
        )
        rows = await cursor.fetchall()
        await cursor.close()
        return [
            {"role": r[0], "content": r[1], "image": r[2]} for r in rows
        ]

    # ---------- 对话 ----------

    async def chat_message_invoke(
        self,
        session_id: str,
        question: str,
        image_base64: str | None = None,
        image_mime: str = "image/jpeg",
    ) -> str | None:
        """一次性回答（非流式）"""
        await self._ensure_ready()
        config: RunnableConfig = {"configurable": {"thread_id": session_id}}
        message = _build_human_message(question, image_base64, image_mime)
        state = await self._agent.ainvoke(message, config=config)
        sr = state.get("structured_response") if isinstance(state, dict) else None
        answer = _structured_answer(sr)
        return answer

    async def chat_message_stream(
        self,
        session_id: str,
        question: str,
        image_base64: str | None = None,
        image_mime: str = "image/jpeg",
    ) -> AsyncIterator[str]:
        """流式回答，逐段 yield 文本增量"""
        await self._ensure_ready()

        image_data_url = (
            f"data:{image_mime or 'image/jpeg'};base64,{image_base64}"
            if image_base64
            else None
        )
        await self._save_message(session_id, "user", question, image_data_url)

        config: RunnableConfig = {"configurable": {"thread_id": session_id}}
        message = _build_human_message(question, image_base64, image_mime)

        answer: str | None = None
        async for event in self._agent.astream(
            message, config=config, stream_mode="updates"
        ):
            for update in event.values():
                if isinstance(update, dict):
                    answer = _structured_answer(update.get("structured_response"))
                    if answer:
                        break
            if answer:
                break

        if not answer:
            state = await self._agent.aget_state(config)
            if state and state.values:
                answer = _structured_answer(state.values.get("structured_response"))
                if not answer:
                    # 兜底：模型先调用搜索工具时 structured_response 可能为空，
                    # 此时从消息列表里最后的 AIMessage 工具调用参数提取答案
                    for msg in reversed(state.values.get("messages", [])):
                        if isinstance(msg, AIMessage):
                            answer = _assistant_answer(msg)
                            if answer:
                                break

        if answer:
            await self._save_message(session_id, "assistant", answer, None)
            step = 8
            for i in range(0, len(answer), step):
                yield answer[i : i + step]
                await asyncio.sleep(0.02)
