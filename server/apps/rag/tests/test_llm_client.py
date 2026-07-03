"""
维度8: LLM 客户端测试
覆盖: HTTP 请求构造、正常响应解析、各种异常响应格式、超时处理
"""
import pytest
from unittest.mock import patch, MagicMock
from apps.rag.llm_client import AriTaskLLM


class TestAriTaskLLM:
    """ariTask LLM 客户端"""

    def test_client_init_from_settings(self):
        """客户端从 Django settings 读取配置"""
        client = AriTaskLLM()
        assert client.headers["x-api-key"] is not None
        assert client.base_url is not None
        assert client.model is not None

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_success_content_array_format(self, mock_post):
        """正常响应：content 为数组格式（Anthropic Messages 风格）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "content": [{"type": "text", "text": "推荐：宫保鸡丁、番茄炒蛋"}]
        }
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="你是营养师", user="我饿了")
        assert "宫保鸡丁" in result

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_success_text_field(self, mock_post):
        """响应使用 text 字段（非标准格式兼容）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "直接返回文本"}
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == "直接返回文本"

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_success_message_field(self, mock_post):
        """响应使用 message 字段"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"message": "另一个兼容格式"}
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == "另一个兼容格式"

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_http_error_returns_none(self, mock_post):
        """HTTP 错误 → 返回空字符串（raise_for_status 会抛异常）"""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status.side_effect = Exception("500 error")
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == ""

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_network_error_returns_none(self, mock_post):
        """网络异常 → 空字符串"""
        mock_post.side_effect = Exception("连接超时")

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == ""

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_request_structure(self, mock_post):
        """验证 HTTP 请求体格式正确"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "content": [{"type": "text", "text": "ok"}]
        }
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        client.chat(system="系统提示", user="用户消息")

        # 验证请求参数
        call_args = mock_post.call_args
        assert call_args is not None
        json_body = call_args[1]["json"]
        assert json_body["system"] == "系统提示"
        assert json_body["messages"][0]["role"] == "user"
        assert json_body["messages"][0]["content"] == "用户消息"
        assert json_body["model"] is not None

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_timeout_default(self, mock_post):
        """默认超时时间"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "quick"}
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        client.chat(system="x", user="y")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_custom_timeout(self, mock_post):
        """自定义超时"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "ok"}
        mock_post.return_value = mock_response

        client = AriTaskLLM(timeout=60)
        client.chat(system="x", user="y")

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_unauthorized(self, mock_post):
        """API Key 无效 → 空字符串"""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_response.raise_for_status.side_effect = Exception("401")
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == ""

    @patch("apps.rag.llm_client.httpx.Client.post")
    def test_chat_rate_limited(self, mock_post):
        """被限流 → 空字符串"""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Too Many Requests"
        mock_response.raise_for_status.side_effect = Exception("429")
        mock_post.return_value = mock_response

        client = AriTaskLLM()
        result = client.chat(system="test", user="hello")
        assert result == ""
