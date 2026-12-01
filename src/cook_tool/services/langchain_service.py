from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy

from cook_tool.services.llm.base_model_actory import BaseModelFactory
from cook_tool.services.tools.tavily_tools import AnswerInfo, search_context


class LangChainService:
    def __init__(self) -> None:
        self._model = BaseModelFactory().create_model()

    def __create_chat_agent(self):
        agent = create_agent(
            model=self._model,
            tools=[search_context],
            system_prompt="""
            你是一个ai助手，可以回答用户的相关菜谱方面的
            """,
            response_format=ToolStrategy(AnswerInfo),
        )
        return agent

    def chatmessage(self, question: str, imagebase64=None) -> str | None:
        return None
