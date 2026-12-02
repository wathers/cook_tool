import sqlite3
import uuid
from datetime import datetime
from typing import Optional

from langchain_core.runnables.config import RunnableConfig

from cook_tool.services.langchain_service import LangchainService


class SessionService:
    def __init__(self) -> None:
        self._init_database()

    def _init_database(self):
        """初始化数据库表"""
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        # 创建 session_info 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS session_info (
                session_id TEXT PRIMARY KEY,
                title TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.commit()
        connection.close()

    def create_new_session(self, title: Optional[str] = None) -> dict:
        """创建新会话

        Args:
            title: 会话标题（可选，默认为 "新会话"）

        Returns:
            dict: 包含 session_id, title, created_at 的字典
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        # 生成唯一 ID
        session_id = str(uuid.uuid4())
        session_title = title or "新会话"
        now = datetime.now().isoformat()

        # 插入数据库
        cursor.execute("""
            INSERT INTO session_info (session_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (session_id, session_title, now, now))

        connection.commit()
        connection.close()

        return {
            "session_id": session_id,
            "title": session_title,
            "created_at": now,
            "updated_at": now
        }

    def update_session_title(self, session_id: str, title: str) -> bool:
        """更新会话标题

        Args:
            session_id: 会话 ID
            title: 新标题

        Returns:
            bool: 是否更新成功
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            UPDATE session_info
            SET title = ?, updated_at = ?
            WHERE session_id = ?
        """, (title, now, session_id))

        success = cursor.rowcount > 0
        connection.commit()
        connection.close()

        return success

    def update_session_timestamp(self, session_id: str) -> bool:
        """更新会话的最后活动时间

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否更新成功
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            UPDATE session_info
            SET updated_at = ?
            WHERE session_id = ?
        """, (now, session_id))

        success = cursor.rowcount > 0
        connection.commit()
        connection.close()

        return success

    def query_session_list(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """查询会话列表

        Args:
            limit: 返回的最大记录数
            offset: 偏移量（用于分页）

        Returns:
            list[dict]: 会话列表，按更新时间倒序排列
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        cursor.execute("""
            SELECT session_id, title, created_at, updated_at
            FROM session_info
            ORDER BY updated_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))

        rows = cursor.fetchall()
        connection.close()

        # 转换为字典列表
        sessions = []
        for row in rows:
            sessions.append({
                "session_id": row[0],
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3]
            })

        return sessions

    def get_session_by_id(self, session_id: str) -> Optional[dict]:
        """根据 ID 获取单个会话信息

        Args:
            session_id: 会话 ID

        Returns:
            Optional[dict]: 会话信息，如果不存在则返回 None
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        cursor.execute("""
            SELECT session_id, title, created_at, updated_at
            FROM session_info
            WHERE session_id = ?
        """, (session_id,))

        row = cursor.fetchone()
        connection.close()

        if row:
            return {
                "session_id": row[0],
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3]
            }
        return None

    def delete_session(self, session_id: str) -> bool:
        """删除会话

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否删除成功
        """
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM session_info
            WHERE session_id = ?
        """, (session_id,))

        success = cursor.rowcount > 0
        connection.commit()
        connection.close()

        return success

    def query_message_of_session(self, session_id: str) -> list[dict[str, str]]:
        """查询会话消息

        Args:
            session_id: 会话 ID

        Returns:
            list[dict]: 消息列表
        """
        result: list[dict[str, str]] = []
        agent = LangchainService().get_agent()
        config: RunnableConfig = {"configurable": {"thread_id": session_id}}

        if agent:
            state = agent.get_state(config=config)
            messages = state.values.get("messages", [])
            for msg in messages:
                print(f"[{msg.type}] {msg.content}")
                result.append({msg.type: msg.content})

        return result
