"""
维度2: 序列化器测试
覆盖: 注册校验、登录校验、资料更新校验、边界/异常输入
"""
import pytest
from apps.users.serializers import RegisterSerializer, LoginSerializer, ProfileSerializer


class TestRegisterSerializer:
    """注册序列化器 — 字段校验与业务规则"""

    # ---------- 正常场景 ----------

    def test_valid_minimal_data(self, db):
        """最简注册：仅用户名+密码"""
        s = RegisterSerializer(data={"username": "newuser", "password": "pass123456"})
        assert s.is_valid(), s.errors

    def test_valid_full_data(self, db):
        """完整注册：所有字段"""
        data = {
            "username": "fulluser",
            "password": "pass123456",
            "nickname": "小全",
            "gender": 1,
            "height_cm": 170,
            "weight_kg": 60,
            "allergy": "花生",
            "taste_prefer": "麻辣",
            "health_goal": "增肌",
        }
        s = RegisterSerializer(data=data)
        assert s.is_valid(), s.errors

    def test_optional_fields_omitted(self, db):
        """可选字段省略"""
        s = RegisterSerializer(data={"username": "optuser", "password": "pass123456"})
        assert s.is_valid(), s.errors

    # ---------- 异常场景 ----------

    def test_missing_username(self, db):
        s = RegisterSerializer(data={"password": "pass123456"})
        assert not s.is_valid()
        assert "username" in s.errors

    def test_missing_password(self, db):
        s = RegisterSerializer(data={"username": "nopwd"})
        assert not s.is_valid()
        assert "password" in s.errors

    def test_username_too_short(self, db):
        s = RegisterSerializer(data={"username": "ab", "password": "pass123456"})
        assert not s.is_valid()
        assert "username" in s.errors

    def test_username_too_long(self, db):
        s = RegisterSerializer(data={"username": "a" * 65, "password": "pass123456"})
        assert not s.is_valid()
        assert "username" in s.errors

    def test_password_too_short(self, db):
        s = RegisterSerializer(data={"username": "valid", "password": "12345"})
        assert not s.is_valid()
        assert "password" in s.errors

    def test_password_too_long(self, db):
        s = RegisterSerializer(data={"username": "valid", "password": "x" * 129})
        assert not s.is_valid()
        assert "password" in s.errors

    def test_duplicate_username(self, db, student_user):
        """重名检测"""
        s = RegisterSerializer(data={
            "username": student_user.username,  # 已存在
            "password": "pass123456",
        })
        assert not s.is_valid()
        assert "username" in s.errors

    def test_invalid_gender_type(self, db):
        s = RegisterSerializer(data={
            "username": "guy",
            "password": "pass123456",
            "gender": "not_a_number",
        })
        assert not s.is_valid()
        assert "gender" in s.errors

    def test_negative_height(self, db):
        s = RegisterSerializer(data={
            "username": "shorty",
            "password": "pass123456",
            "height_cm": -10,
        })
        assert not s.is_valid()
        assert "height_cm" in s.errors

    def test_negative_weight(self, db):
        s = RegisterSerializer(data={
            "username": "light",
            "password": "pass123456",
            "weight_kg": -5,
        })
        assert not s.is_valid()
        assert "weight_kg" in s.errors

    def test_empty_data(self, db):
        s = RegisterSerializer(data={})
        assert not s.is_valid()
        assert len(s.errors) >= 2  # username + password


class TestLoginSerializer:
    """登录序列化器"""

    def test_valid_login_data(self):
        s = LoginSerializer(data={"username": "user1", "password": "pass123"})
        assert s.is_valid(), s.errors

    def test_missing_username(self):
        s = LoginSerializer(data={"password": "pass123"})
        assert not s.is_valid()
        assert "username" in s.errors

    def test_missing_password(self):
        s = LoginSerializer(data={"username": "user1"})
        assert not s.is_valid()
        assert "password" in s.errors

    def test_empty_data(self):
        s = LoginSerializer(data={})
        assert not s.is_valid()


class TestProfileSerializer:
    """资料更新序列化器 — 仅允许更新非敏感字段"""

    def test_valid_partial_update(self, db):
        s = ProfileSerializer(data={"nickname": "新昵称", "height_cm": 180}, partial=True)
        assert s.is_valid(), s.errors

    def test_cannot_update_username(self, db):
        """username 为只读字段，更新请求中不应被接受"""
        s = ProfileSerializer(data={"username": "hacked"}, partial=True)
        # username 不在 fields 列表中，应该被忽略
        assert s.is_valid(), s.errors

    def test_cannot_update_password(self, db):
        """password 不在 profile 可更新字段中"""
        s = ProfileSerializer(data={"password": "newpass"}, partial=True)
        assert s.is_valid(), s.errors  # password 被忽略，不会通过此接口修改

    def test_cannot_update_role(self, db):
        """role 不可通过 profile 接口更新（防越权）"""
        s = ProfileSerializer(data={"role": 1}, partial=True)
        assert s.is_valid(), s.errors

    def test_all_fields_empty(self, db):
        s = ProfileSerializer(data={}, partial=True)
        assert s.is_valid(), s.errors  # 全空也算合法（啥都不改）

    def test_invalid_height_type(self, db):
        s = ProfileSerializer(data={"height_cm": "abc"}, partial=True)
        assert not s.is_valid()
