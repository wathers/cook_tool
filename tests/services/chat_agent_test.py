import unittest

from cook_tool.services.langchain_service import LangchainService
from cook_tool.services.session_service import SessionService
from cook_tool.utils.utils import convert_image_to_base64


class MyTestCase(unittest.TestCase):
    def test_langchain_service_chat_message(self):
        image_base64 = convert_image_to_base64(
            "/Users/mac/Downloads/image_719151540467366.png"
        )

        langchain_service = LangchainService()
        session_id = SessionService().create_new_session()
        response = langchain_service.chat_message_stream(
            session_id, "图片中的菜品都能做哪些菜呢？", image_base64
        )
        for res in response:
            print(res)


if __name__ == "__main__":
    unittest.main()
