import sqlite3

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver

from cook_tool.services.llm.base_model_actory import BaseModelFactory
from cook_tool.services.tools.tavily_tools import AnswerInfo, search_context


class LangChainService:
    def __init__(self) -> None:
        self._model = BaseModelFactory().create_model()
        self._agent = self.__create_chat_agent()

    def __get_checkpoint(self) -> SqliteSaver:
        """获取checkpoint来存储会话"""
        connection = sqlite3.connect("data/chat_history.db", check_same_thread=False)
        return SqliteSaver(connection)

    def __create_chat_agent(self):
        agent = create_agent(
            model=self._model,
            tools=[search_context],
            system_prompt="""
            你是一个做菜的高手，可以回答用户的相关菜谱方面的
            如果用户上传了图片，你需要识别图片内容，图片的内容为菜品的原材料，让后根据这些原材料，结合用户的提问，给出相关的菜谱建议
            你需要根据菜品来做出推荐，需要根据菜品的原材料来做出推荐，不能推荐与菜品原材料无关的菜谱,
            你优先使用搜索工具去搜索内容，如果搜索不到你才根据你自己的知识去回答问题，如果不知道就直接告诉用户，暂时没有找到内容
            """,
            response_format=ToolStrategy(AnswerInfo),
            checkpointer=self.__get_checkpoint(),
        )
        return agent

    def chat_message_invoke(
            self, session_id: str, question: str, imagebase64=None
    ) -> str | None:
        thread_config: RunnableConfig = {"configurable": {"thread_id": session_id}}
        message = HumanMessage(content=question)
        if imagebase64:
            message = HumanMessage(
                content=[
                    {"type": "text", "text": question},
                    {
                        "type": "image",
                        "base64": imagebase64,
                        "mime_type": "image/jpeg",
                    },
                ]
            )
        ai_response = self._agent.invoke(message, thread_config=thread_config)
        return ai_response["messages"][-1]["content"] if ai_response else None

    def chat_message_stream(self, session_id: str, question: str, imagebase64=None):
        """流式回答"""
        thread_config = {"configurable": {"thread_id": session_id}}
        message = HumanMessage(content=question)
        if imagebase64:
            message = HumanMessage(
                content=[
                    {"type": "text", "text": question},
                    {
                        "type": "image",
                        "base64": imagebase64,
                        "mime_type": "image/jpeg",
                    },
                ]
            )
        return self._agent.stream(message, thread_config=thread_config, stream_mode="messages")
