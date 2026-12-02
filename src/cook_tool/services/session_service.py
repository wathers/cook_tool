import uuid


class SessionService:

    def __init__(self) -> None:
        pass

    def create_new_session(self) -> str:
        """生成一个MD5的唯一id"""
        return str(uuid.uuid4())

    def query_message_of_session(self, session_id):
        """查询会话消息"""
        return []

    def query_session_list(self):
        """查询session的会话list"""
        return []