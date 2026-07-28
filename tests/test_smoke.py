import http.client
import json
import threading
import unittest
from unittest.mock import patch

from app_compat import Handler, ThreadingHTTPServer, _history_lock, conversations


class AppSmokeTest(unittest.TestCase):
    def setUp(self):
        with _history_lock:
            conversations.clear()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.daemon = True
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        with _history_lock:
            conversations.clear()

    def request(self, method, path, payload=None):
        body = None
        headers = {}
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(body))

        connection = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            content = response.read()
            return response.status, response.getheader("Content-Type"), content
        finally:
            connection.close()

    def test_home_and_status(self):
        status, content_type, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("玑哥 · 数字分身".encode("utf-8"), body)

        status, content_type, body = self.request("GET", "/api/status")
        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["model"], "deepseek-chat")
        self.assertGreater(data["prompt_length"], 1000)

    def test_chat_and_clear(self):
        with patch.object(Handler, "call_deepseek", return_value="测试通过"):
            status, content_type, body = self.request(
                "POST",
                "/api/chat",
                {"message": "你好", "session_id": "smoke-test"},
            )

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["reply"], "测试通过")
        self.assertEqual(data["session_id"], "smoke-test")

        status, _, body = self.request(
            "POST",
            "/api/clear",
            {"session_id": "smoke-test"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body.decode("utf-8"))["status"], "ok")
        self.assertNotIn("smoke-test", conversations)


if __name__ == "__main__":
    unittest.main()
