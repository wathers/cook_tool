import os

from dotenv import load_dotenv
from langchain.chat_models import BaseChatModel, init_chat_model


class BaseModelFactory:
    def __init__(self) -> None:
        load_dotenv()
        self._MODEL_URL = os.getenv("MODEL_URL")
        self._MODEL_NAME = os.getenv("MODEL_NAME")
        self._API_KEY = os.getenv("API_KEY")

    def create_model(self) -> BaseChatModel:
        llm_model = init_chat_model(
            model=self._MODEL_NAME, base_url=self._MODEL_URL, api_key=self._API_KEY
        )
        return llm_model
