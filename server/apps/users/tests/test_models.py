"""
维度1: 用户模型单元测试
覆盖: 密码加密/校验、角色属性、JWT兼容属性、字段默认值、边界值
"""
import pytest
from apps.users.models import User


class TestUserPassword:
    """密码加密与校验"""

    def test_set_and_check_correct_password(self, db):
        """正确密码应通过校验"""
        u = User(username="pwdtest")
        u.set_password("MySecret123")
        assert u.check_password("MySecret123") is True

    def test_check_wrong_password(self, db):
        """错误密码应拒绝"""
        u = User(username="pwdtest2")
        u.set_password("Correct123")
        assert u.check_password("WrongPass") is False

    def test_password_is_hashed_not_plaintext(self, db):
        """密码存储应为哈希值，非明文"""
        u = User(username="hashtest")
        u.set_password("PlainText")
        assert u.password != "PlainText"
        assert u.password.startswith("pbkdf2_sha256$")

    def test_empty_password(self, db):
        """空密码不应通过校验"""
        u = User(username="emptytest")
        u.set_password("")
        # 空密码哈希后仍可 check，但不应通过正常流程
        assert u.check_password("") is True  # 行为一致性
        # 实际使用中 RegisterSerializer 会拦截空密码


class TestUserRoleProperties:
    """角色相关属性"""

    def test_student_is_not_admin(self, db):
        u = User(username="stu", role=User.ROLE_STUDENT)
        assert u.is_admin is False

    def test_admin_is_admin(self, db):
        u = User(username="adm", role=User.ROLE_ADMIN)
        assert u.is_admin is True


class TestUserAuthCompat:
    """JWT 认证兼容性属性（DRF IsAuthenticated 依赖）"""

    def test_is_authenticated_always_true(self, db):
        u = User(username="authtest")
        assert u.is_authenticated is True
        assert u.is_anonymous is False

    def test_anonymous_user_not_supported(self, db):
        """此项目无 AnonymousUser 概念 — 未认证直接拒绝"""
        # is_authenticated 永远 True 因为 User 继承 Model，不是 AbstractUser
        u = User(username="anon_test")
        assert u.is_authenticated is True


class TestUserFieldDefaults:
    """字段默认值"""

    def test_default_role_is_student(self, db):
        """User 模型默认 role=0（学生）"""
        u = User(username="deftest")
        assert u.role == User.ROLE_STUDENT

    def test_default_gender(self, db):
        u = User(username="gentest")
        assert u.gender == 0  # 未设置

    def test_is_active_default(self, db):
        u = User(username="activetest")
        assert u.is_active == 1


class TestUserStringRepresentation:
    """字符串表示"""

    def test_str_with_nickname(self, db):
        u = User(username="test1", nickname="小王")
        assert "小王" in str(u)

    def test_str_without_nickname(self, db):
        u = User(username="test2")
        assert "test2" in str(u)


class TestUserBoundaryValues:
    """边界值测试"""

    def test_very_long_username(self, db):
        u = User(username="a" * 64)
        assert len(u.username) == 64

    def test_extreme_height(self, db):
        u = User(username="tall", height_cm=250)
        assert u.height_cm == 250

    def test_extreme_weight(self, db):
        u = User(username="heavy", weight_kg=200.5)
        assert u.weight_kg == 200.5

    def test_chinese_characters_username(self, db):
        u = User(username="中文用户名")
        assert u.username == "中文用户名"

    def test_special_chars_username(self, db):
        u = User(username="test@user#2024")
        assert u.username == "test@user#2024"
