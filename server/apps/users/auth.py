"""
基于 JWT 的自定义认证
- 学生和管理员一套流程
- Token 有效期 12h
"""
import time
import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import User

TOKEN_TTL = 12 * 3600


def make_token(user: User) -> str:
    """生成 JWT"""
    payload = {"uid": user.id, "role": user.role, "exp": int(time.time()) + TOKEN_TTL}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


class JWTAuthentication(BaseAuthentication):
    """DRF 认证类：从 Authorization: Bearer <token> 中解析用户"""

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith("Bearer "):
            return None
        token = header[7:].strip()
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        except jwt.PyJWTError as e:
            raise AuthenticationFailed(f"token 无效: {e}")
        user = User.objects.filter(id=payload["uid"], is_active=1).first()
        if not user:
            raise AuthenticationFailed("用户不存在或已停用")
        return (user, token)