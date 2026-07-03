"""
自定义 LLM 客户端 —— 适配 https://www.aritask.com/v1/messages
接口格式仿 Anthropic Messages：{model, messages:[{role,content}], max_tokens}
返回 {content:[{type:'text', text:'...'}]} 或直接 text 字段，做兼容解析
"""
import httpx
from django.conf import settings


class AriTaskLLM:
    """封装远程 LLM 调用"""

    def __init__(self, model: str | None = None, timeout: float = 30.0):
        self.model    = model or settings.LLM_MODEL
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.endpoint = settings.LLM_ENDPOINT
        self.headers  = {
            "x-api-key":    settings.LLM_API_KEY,
            "content-type": "application/json",
        }
        self.timeout = timeout

    def chat(self, system: str, user: str, max_tokens: int = 800) -> str:
        """一次性对话"""
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        url = f"{self.base_url}{self.endpoint}"
        try:
            with httpx.Client(timeout=self.timeout) as cli:
                r = cli.post(url, headers=self.headers, json=payload)
                r.raise_for_status()
                data = r.json()
            # 兼容 anthropic 格式
            if "content" in data and isinstance(data["content"], list):
                return "".join(c.get("text", "") for c in data["content"] if c.get("type") == "text")
            return data.get("text") or data.get("message", "")
        except Exception:
            return ""