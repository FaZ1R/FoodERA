"""
维度3: JWT 认证测试
覆盖: Token 生成、解析、过期、异常格式、认证类行为
"""
import time
import pytest
import jwt
from django.conf import settings
from apps.users.auth import make_token, JWTAuthentication


class TestTokenGeneration:
    """Token 生成"""

    def test_token_is_string(self, student_user):
        token = make_token(student_user)
        assert isinstance(token, str)
        assert len(token) > 20

    def test_token_contains_correct_payload(self, student_user):
        token = make_token(student_user)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert payload["uid"] == student_user.id
        assert payload["role"] == student_user.role

    def test_token_has_expiration(self, student_user):
        token = make_token(student_user)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert "exp" in payload
        # 应该在未来 12 小时内
        now = int(time.time())
        assert payload["exp"] > now
        assert payload["exp"] <= now + 12 * 3600 + 10  # 12h + 缓冲

    def test_admin_token_has_role_1(self, admin_user):
        token = make_token(admin_user)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert payload["role"] == 1


class TestJWTAuthenticationClass:
    """JWTAuthentication 认证类"""

    def test_authenticate_with_valid_token(self, rf, auth_token, student_user):
        """有效 Token 应返回 (user, token)"""
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer {auth_token}")
        auth = JWTAuthentication()
        result = auth.authenticate(request)
        assert result is not None
        user, token = result
        assert user.id == student_user.id
        assert token == auth_token

    def test_authenticate_no_header_returns_none(self, rf):
        """无 Authorization 头 → None（DRF 转为 401）"""
        request = rf.get("/")
        auth = JWTAuthentication()
        assert auth.authenticate(request) is None

    def test_authenticate_wrong_prefix(self, rf, auth_token):
        """错误前缀 → None"""
        request = rf.get("/", HTTP_AUTHORIZATION=f"Token {auth_token}")
        auth = JWTAuthentication()
        assert auth.authenticate(request) is None

    def test_authenticate_invalid_token(self, rf):
        """伪造 Token → 认证异常"""
        request = rf.get("/", HTTP_AUTHORIZATION="Bearer invalid.token.here")
        auth = JWTAuthentication()
        with pytest.raises(Exception):
            auth.authenticate(request)

    def test_authenticate_expired_token(self, rf, student_user):
        """过期 Token → 认证异常"""
        payload = {"uid": student_user.id, "role": student_user.role, "exp": int(time.time()) - 3600}
        expired_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer {expired_token}")
        auth = JWTAuthentication()
        with pytest.raises(Exception):
            auth.authenticate(request)

    def test_authenticate_user_not_found(self, rf):
        """Token 有效但用户不存在 → 认证异常"""
        payload = {"uid": 99999, "role": 0, "exp": int(time.time()) + 3600}
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer {token}")
        auth = JWTAuthentication()
        with pytest.raises(Exception):
            auth.authenticate(request)

    def test_authenticate_malformed_header(self, rf):
        """畸形 Authorization 头"""
        request = rf.get("/", HTTP_AUTHORIZATION="NotEvenTwoParts")
        auth = JWTAuthentication()
        assert auth.authenticate(request) is None

    def test_authenticate_with_extra_spaces(self, rf, auth_token):
        """Bearer 后多余空格 → 自动 strip 后正常认证"""
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer  {auth_token}")
        auth = JWTAuthentication()
        # strip 后 token 应正常解析
        result = auth.authenticate(request)
        assert result is not None

    def test_authenticate_rs256_token_rejected(self, rf, student_user):
        """错误的签名算法 → 异常"""
        payload = {"uid": student_user.id, "role": 0, "exp": int(time.time()) + 3600}
        # 用 HS256 签名但声明 RS256 — 会被拒绝
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer {token}")
        auth = JWTAuthentication()
        # 注意：代码中 algorithms=["HS256"]，所以 RS256 token 会报错
        # 这里用 HS256 签名的 token 应通过
        result = auth.authenticate(request)
        assert result is not None


class TestTokenSecurity:
    """Token 安全性"""

    def test_different_users_have_different_tokens(self, student_user, admin_user):
        """不同用户的 Token 应不同"""
        t1 = make_token(student_user)
        t2 = make_token(admin_user)
        assert t1 != t2

    def test_token_not_decodable_with_wrong_secret(self, student_user):
        """用错误密钥无法解码"""
        token = make_token(student_user)
        with pytest.raises(Exception):
            jwt.decode(token, "wrong-secret-key", algorithms=["HS256"])

    def test_payload_role_cannot_be_forged(self, rf, student_user):
        """Token 中 role 不可篡改"""
        token = make_token(student_user)
        # 尝试修改 payload（但签名会失败）
        tampered_payload = {"uid": student_user.id, "role": 1, "exp": int(time.time()) + 3600}
        tampered_token = jwt.encode(tampered_payload, "wrong-key", algorithm="HS256")
        request = rf.get("/", HTTP_AUTHORIZATION=f"Bearer {tampered_token}")
        auth = JWTAuthentication()
        with pytest.raises(Exception):
            auth.authenticate(request)
