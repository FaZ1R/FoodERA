"""
维度4: 用户 API 视图测试 (集成测试)
覆盖: 注册/登录/资料 完整请求-响应链路
"""
import pytest
from apps.users.models import User


class TestRegisterAPI:
    """POST /api/users/register/"""

    def test_register_success(self, api_client, db):
        """正常注册：返回 201 + 用户 id"""
        resp = api_client.post("/api/users/register/", {
            "username": "newstudent",
            "password": "pass123456",
            "nickname": "新同学",
        }, format="json")
        assert resp.status_code == 201
        assert resp.data["msg"] == "ok"
        assert "id" in resp.data

    def test_register_creates_user_in_db(self, api_client, db):
        """注册后数据库中存在该用户"""
        api_client.post("/api/users/register/", {
            "username": "dbuser",
            "password": "pass123456",
        }, format="json")
        assert User.objects.filter(username="dbuser").exists()

    def test_register_default_role_is_student(self, api_client, db):
        """注册用户默认 role=0（学生），非管理员"""
        resp = api_client.post("/api/users/register/", {
            "username": "rolecheck",
            "password": "pass123456",
        }, format="json")
        uid = resp.data["id"]
        u = User.objects.get(id=uid)
        assert u.role == User.ROLE_STUDENT

    def test_register_password_is_hashed(self, api_client, db):
        """注册后密码被哈希存储"""
        api_client.post("/api/users/register/", {
            "username": "hashcheck",
            "password": "MyPlainText",
        }, format="json")
        u = User.objects.get(username="hashcheck")
        assert u.password != "MyPlainText"
        assert u.check_password("MyPlainText")

    def test_register_duplicate_username(self, api_client, student_user):
        """重名注册 → 400"""
        resp = api_client.post("/api/users/register/", {
            "username": student_user.username,
            "password": "pass123456",
        }, format="json")
        assert resp.status_code == 400

    def test_register_missing_password(self, api_client, db):
        """缺少密码 → 400"""
        resp = api_client.post("/api/users/register/", {
            "username": "nopwd",
        }, format="json")
        assert resp.status_code == 400

    def test_register_short_password(self, api_client, db):
        """密码太短 → 400"""
        resp = api_client.post("/api/users/register/", {
            "username": "shortpwd",
            "password": "12345",
        }, format="json")
        assert resp.status_code == 400

    def test_register_with_all_optional_fields(self, api_client, db):
        """完整字段注册"""
        resp = api_client.post("/api/users/register/", {
            "username": "complete",
            "password": "pass123456",
            "nickname": "全字段",
            "gender": 1,
            "height_cm": 178,
            "weight_kg": 70,
            "allergy": "芒果,花生",
            "taste_prefer": "麻辣",
            "health_goal": "增肌",
        }, format="json")
        assert resp.status_code == 201
        u = User.objects.get(username="complete")
        assert u.nickname == "全字段"
        assert u.height_cm == 178
        assert u.allergy == "芒果,花生"


class TestLoginAPI:
    """POST /api/users/login"""

    def test_login_success(self, api_client, student_user):
        """正确账号密码 → 200 + token"""
        resp = api_client.post("/api/users/login/", {
            "username": student_user.username,
            "password": "pass123456",
        }, format="json")
        assert resp.status_code == 200
        assert "token" in resp.data
        assert resp.data["user"]["nickname"] == student_user.nickname

    def test_login_wrong_password(self, api_client, student_user):
        """错误密码 → 400"""
        resp = api_client.post("/api/users/login/", {
            "username": student_user.username,
            "password": "wrongpassword",
        }, format="json")
        assert resp.status_code == 400

    def test_login_nonexistent_user(self, api_client, db):
        """不存在的用户 → 400"""
        resp = api_client.post("/api/users/login/", {
            "username": "ghost_user",
            "password": "whatever",
        }, format="json")
        assert resp.status_code == 400

    def test_login_missing_fields(self, api_client, db):
        """缺少字段 → 400"""
        resp = api_client.post("/api/users/login/", {"username": "x"}, format="json")
        assert resp.status_code == 400

    def test_login_returns_user_info(self, api_client, student_user):
        """返回体包含用户基本信息"""
        resp = api_client.post("/api/users/login/", {
            "username": student_user.username,
            "password": "pass123456",
        }, format="json")
        user_info = resp.data["user"]
        assert user_info["id"] == student_user.id
        assert user_info["role"] == student_user.role

    def test_admin_login_returns_admin_role(self, api_client, admin_user):
        """管理员登录返回 role=1"""
        resp = api_client.post("/api/users/login/", {
            "username": admin_user.username,
            "password": "admin123456",
        }, format="json")
        assert resp.data["user"]["role"] == 1


class TestProfileAPI:
    """GET/PUT /api/users/profile"""

    def test_get_profile_authenticated(self, api_client, student_user, auth_headers):
        """已认证：返回完整资料"""
        resp = api_client.get("/api/users/profile/", **auth_headers)
        assert resp.status_code == 200
        assert resp.data["username"] == student_user.username
        assert resp.data["nickname"] == student_user.nickname
        assert resp.data["height_cm"] == student_user.height_cm

    def test_get_profile_unauthenticated(self, api_client, db):
        """未认证 → 403"""
        resp = api_client.get("/api/users/profile/")
        assert resp.status_code == 403

    def test_update_profile_nickname(self, api_client, student_user, auth_headers):
        """更新昵称"""
        resp = api_client.put("/api/users/profile/",
                              {"nickname": "新昵称"}, format="json", **auth_headers)
        assert resp.status_code == 200
        student_user.refresh_from_db()
        assert student_user.nickname == "新昵称"

    def test_update_profile_multiple_fields(self, api_client, student_user, auth_headers):
        """同时更新多个字段"""
        resp = api_client.put("/api/users/profile/", {
            "nickname": "变身",
            "height_cm": 180,
            "weight_kg": 75,
            "taste_prefer": "清淡",
        }, format="json", **auth_headers)
        assert resp.status_code == 200
        student_user.refresh_from_db()
        assert student_user.nickname == "变身"
        assert student_user.height_cm == 180

    def test_update_profile_partial(self, api_client, student_user, auth_headers):
        """只传一个字段（partial 更新）"""
        old_nickname = student_user.nickname
        resp = api_client.put("/api/users/profile/",
                              {"health_goal": "减脂"}, format="json", **auth_headers)
        assert resp.status_code == 200
        student_user.refresh_from_db()
        assert student_user.health_goal == "减脂"
        assert student_user.nickname == old_nickname  # 未改

    def test_update_profile_cannot_change_username(self, api_client, student_user, auth_headers):
        """不可通过 profile 修改用户名"""
        old_username = student_user.username
        resp = api_client.put("/api/users/profile/",
                              {"username": "hijacked"}, format="json", **auth_headers)
        assert resp.status_code == 200  # username 被忽略
        student_user.refresh_from_db()
        assert student_user.username == old_username

    def test_update_profile_cannot_change_role(self, api_client, student_user, auth_headers):
        """不可通过 profile 越权提升角色"""
        resp = api_client.put("/api/users/profile/",
                              {"role": 1}, format="json", **auth_headers)
        assert resp.status_code == 200
        student_user.refresh_from_db()
        assert student_user.role == User.ROLE_STUDENT  # 角色未被修改
