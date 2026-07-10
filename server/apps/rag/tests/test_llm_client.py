"""
维度8: LLM 客户端测试
覆盖: HTTP 请求构造、正常响应解析、各种异常响应格式、超时处理
"""
import pytest
from unittest.mock import patch, MagicMock
from apps.rag.llm_client import BailianLLM


class TestBailianLLM:
    """阿里云百炼 AI 应用客户端"""

    def test_client_init_from_settings(self):
        """客户端从 Django settings 读取配置"""
        client = BailianLLM()
        assert client.api_key is not None
        assert client.app_id is not None
        assert client.base_url is not None

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_success_output_text(self, mock_post):
        """正常响应：output.text 字段"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": {"text": "推荐：宫保鸡丁、番茄炒蛋", "session_id": "abc123"},
            "request_id": "req-001",
            "usage": {"input_tokens": 100, "output_tokens": 50},
        }
        mock_post.return_value = mock_response

        client = BailianLLM()
        result = client.chat(system="你是营养师", user="我饿了")
        assert "宫保鸡丁" in result

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_success_empty_output(self, mock_post):
        """响应 output 为空对象"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": {},
            "request_id": "req-002",
        }
        mock_post.return_value = mock_response

        client = BailianLLM()
        result = client.chat(system="test", user="hello")
        assert result == ""

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_http_error_raises(self, mock_post):
        """HTTP 错误 → 抛出异常"""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status.side_effect = Exception("500 error")
        mock_post.return_value = mock_response

        client = BailianLLM()
        with pytest.raises(Exception):
            client.chat(system="test", user="hello")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_network_error_raises(self, mock_post):
        """网络异常 → 抛出异常"""
        mock_post.side_effect = Exception("连接超时")

        client = BailianLLM()
        with pytest.raises(Exception):
            client.chat(system="test", user="hello")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_request_structure(self, mock_post):
        """验证 HTTP 请求体格式正确（百炼应用 API 格式）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": {"text": "ok"},
        }
        mock_post.return_value = mock_response

        client = BailianLLM()
        client.chat(system="系统提示", user="用户消息")

        # 验证请求参数
        call_args = mock_post.call_args
        assert call_args is not None
        json_body = call_args[1]["json"]
        # 百炼应用 API 请求体格式
        assert "input" in json_body
        assert "系统提示" in json_body["input"]["prompt"]
        assert "用户消息" in json_body["input"]["prompt"]
        assert "parameters" in json_body
        assert "debug" in json_body

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_request_url_contains_app_id(self, mock_post):
        """验证请求 URL 包含 app_id"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": {"text": "ok"},
        }
        mock_post.return_value = mock_response

        client = BailianLLM()
        client.chat(system="x", user="y")

        call_args = mock_post.call_args
        url = call_args[0][0]  # positional arg: url
        assert "/api/v1/apps/" in url
        assert client.app_id in url
        assert "/completion" in url

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_request_auth_header(self, mock_post):
        """验证 Authorization 头格式为 Bearer"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": {"text": "ok"},
        }
        mock_post.return_value = mock_response

        client = BailianLLM()
        client.chat(system="x", user="y")

        call_args = mock_post.call_args
        headers = call_args[1]["headers"]
        assert headers["Authorization"].startswith("Bearer ")
        assert client.api_key in headers["Authorization"]
        assert headers["Content-Type"] == "application/json"

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_timeout_default(self, mock_post):
        """默认超时时间"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"output": {"text": "quick"}}
        mock_post.return_value = mock_response

        client = BailianLLM()
        client.chat(system="x", user="y")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_custom_timeout(self, mock_post):
        """自定义超时"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"output": {"text": "ok"}}
        mock_post.return_value = mock_response

        client = BailianLLM(timeout=60)
        client.chat(system="x", user="y")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_unauthorized(self, mock_post):
        """API Key 无效 → 抛出异常"""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_response.raise_for_status.side_effect = Exception("401")
        mock_post.return_value = mock_response

        client = BailianLLM()
        with pytest.raises(Exception):
            client.chat(system="test", user="hello")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_rate_limited(self, mock_post):
        """被限流 → 抛出异常"""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Too Many Requests"
        mock_response.raise_for_status.side_effect = Exception("429")
        mock_post.return_value = mock_response

        client = BailianLLM()
        with pytest.raises(Exception):
            client.chat(system="test", user="hello")
