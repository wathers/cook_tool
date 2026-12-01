from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from pydantic import BaseModel, Field


class Refecence(BaseModel):
    title: str = Field(description="返回的查询结果的中 title字段")
    url: str = Field(description="返回的查询结果的中 url字段")


class AnswerInfo(BaseModel):
    answer: str = Field(description="返回的查询结果的中 answer字段")
    refecences: list[Refecence] = Field(description="返回的查询结果的中 refecences字段")


@tool
def search_context(query: str) -> str:
    """搜索内容
    Args:
        query (str): 搜索查询
    Returns:
        str: 搜索结果
    """
    search_tool = TavilySearch(
        max_results=3,
        topic="general",
    )
    return search_tool.invoke(query)
