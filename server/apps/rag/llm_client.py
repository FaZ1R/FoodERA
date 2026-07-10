"""
阿里云百炼 AI 应用客户端
调用百炼应用 API: POST https://dashscope.aliyuncs.com/api/v1/apps/{APP_ID}/completion
鉴权方式: Authorization: Bearer {API_KEY}
请求体: {"input": {"prompt": "..."}, "parameters": {}, "debug": {}}
响应体: {"output": {"text": "...", "session_id": "..."}, "request_id": "...", "usage": {...}}
"""
import httpx
from django.conf import settings


class BailianLLM:
    """阿里云百炼 AI 应用客户端"""

    def __init__(self, timeout: float = 60.0):
        self.api_key  = settings.BAILIAN_API_KEY
        self.app_id   = settings.BAILIAN_APP_ID
        self.base_url = getattr(settings, 'BAILIAN_BASE_URL', 'https://dashscope.aliyuncs.com').rstrip("/")
        self.timeout  = timeout

    def chat(self, system: str, user: str) -> str:
        """
        调用百炼应用，将系统提示词与用户输入合并为 prompt 发送。
        返回应用输出的文本内容。
        """
        prompt = f"{system}\n\n{user}"
        url = f"{self.base_url}/api/v1/apps/{self.app_id}/completion"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "input": {
                "prompt": prompt,
            },
            "parameters": {},
            "debug": {},
        }
        try:
            with httpx.Client(timeout=self.timeout) as cli:
                r = cli.post(url, headers=headers, json=payload)
                r.raise_for_status()
                data = r.json()
            output = data.get("output", {})
            return output.get("text", "")
        except Exception as e:
            print(f"[BailianLLM] 调用失败: {e}")
            raise
