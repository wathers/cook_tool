import unittest

from cook_tool.services.session_service import SessionService


class MyTestCase(unittest.TestCase):
    def test_session_message(self):
        result_list = SessionService().query_message_of_session(
            "64c77ce2-5730-40c0-96f4-d5a32dae8e88"
        )
        for res in result_list:
            print(res)


if __name__ == "__main__":
    unittest.main()
