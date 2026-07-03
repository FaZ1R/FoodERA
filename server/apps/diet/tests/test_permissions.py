"""
维度6: 权限控制测试
覆盖: IsAdminOrReadOnly、学生角色限制、管理员全权限、未认证拦截
"""
import pytest


class TestIsAdminOrReadOnly:
    """自定义权限类 IsAdminOrReadOnly"""

    # ---------- 学生权限 ----------

    def test_student_can_list_dishes(self, api_client, auth_headers, sample_dishes):
        """学生 GET /api/diet/dishes/ → 200"""
        resp = api_client.get("/api/diet/dishes/", **auth_headers)
        assert resp.status_code == 200
        assert len(resp.data["results"]) >= 1

    def test_student_cannot_create_dish(self, api_client, auth_headers, sample_dishes):
        """学生 POST /api/diet/dishes/ → 403"""
        resp = api_client.post("/api/diet/dishes/", {
            "name": "学生想加菜", "calorie": 100, "price": 10,
            "merchant_id": sample_dishes[0].merchant_id,
        }, format="json", **auth_headers)
        assert resp.status_code == 403

    def test_student_cannot_delete_dish(self, api_client, auth_headers, sample_dishes):
        """学生 DELETE → 403"""
        resp = api_client.delete(
            f"/api/diet/dishes/{sample_dishes[0].id}/", **auth_headers
        )
        assert resp.status_code == 403

    def test_student_cannot_update_dish(self, api_client, auth_headers, sample_dishes):
        """学生 PUT → 403"""
        resp = api_client.put(
            f"/api/diet/dishes/{sample_dishes[0].id}/",
            {"name": "学生想改名"}, format="json", **auth_headers
        )
        assert resp.status_code == 403

    def test_student_can_view_single_dish(self, api_client, auth_headers, sample_dishes):
        """学生 GET /api/diet/dishes/{id}/ → 200"""
        resp = api_client.get(
            f"/api/diet/dishes/{sample_dishes[0].id}/", **auth_headers
        )
        assert resp.status_code == 200

    # ---------- 管理员权限 ----------

    def test_admin_can_create_dish(self, api_client, admin_headers, sample_dishes):
        """管理员 POST → 201"""
        resp = api_client.post("/api/diet/dishes/", {
            "name": "管理员新菜",
            "category": "小吃",
            "calorie": 300,
            "price": 8.5,
            "merchant_id": sample_dishes[0].merchant_id,
        }, format="json", **admin_headers)
        assert resp.status_code == 201

    def test_admin_can_update_dish(self, api_client, admin_headers, sample_dishes):
        """管理员 PUT → 200"""
        resp = api_client.put(
            f"/api/diet/dishes/{sample_dishes[0].id}/",
            {"name": "已改名", "calorie": sample_dishes[0].calorie,
             "price": sample_dishes[0].price,
             "merchant_id": sample_dishes[0].merchant_id},
            format="json", **admin_headers
        )
        assert resp.status_code == 200

    def test_admin_can_delete_dish(self, api_client, admin_headers, sample_dishes):
        """管理员 DELETE → 204"""
        dish = sample_dishes[-1]
        resp = api_client.delete(
            f"/api/diet/dishes/{dish.id}/", **admin_headers
        )
        assert resp.status_code == 204

    # ---------- 未认证 ----------

    def test_unauthenticated_list_dishes(self, api_client, sample_dishes):
        """未认证 GET → 403（IsAdminOrReadOnly 继承 IsAuthenticated，要求认证）"""
        resp = api_client.get("/api/diet/dishes/")
        assert resp.status_code == 403

    def test_unauthenticated_create_dish(self, api_client, db):
        """未认证 POST → 403"""
        resp = api_client.post("/api/diet/dishes/", {
            "name": "anonymous_dish", "calorie": 100, "price": 10,
        }, format="json")
        assert resp.status_code == 403


class TestMealHistoryPermissions:
    """用餐历史权限：用户只能看/写自己的"""

    def test_student_can_view_own_history(self, api_client, auth_headers, meal_records):
        """学生 GET 自己历史 → 200"""
        resp = api_client.get("/api/diet/history/", **auth_headers)
        assert resp.status_code == 200

    def test_student_can_add_own_history(self, api_client, auth_headers, sample_dishes):
        """学生 POST 用餐记录 → 201"""
        resp = api_client.post("/api/diet/history/", {
            "dish_id": sample_dishes[0].id,
            "rating": 4,
        }, format="json", **auth_headers)
        assert resp.status_code == 201

    def test_different_user_has_empty_history(self, api_client, admin_headers, meal_records):
        """管理员看不到学生的用餐历史（查询过滤）"""
        resp = api_client.get("/api/diet/history/", **admin_headers)
        assert resp.status_code == 200
        # 管理员没有用餐记录
        assert len(resp.data["results"]) == 0

    def test_cannot_delete_others_history(self, api_client, admin_headers, meal_records):
        """管理员不能删除学生的用餐记录（查询过滤，返回404）"""
        resp = api_client.delete(
            f"/api/diet/history/{meal_records[0].id}/", **admin_headers
        )
        assert resp.status_code == 404


class TestRAGPermissions:
    """RAG 端点权限"""

    def test_hungry_requires_auth(self, api_client, db):
        """未认证 → 403"""
        resp = api_client.post("/api/rag/hungry/")
        assert resp.status_code == 403

    def test_student_can_call_hungry(self, api_client, auth_headers, sample_dishes):
        """学生可调用我饿了"""
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        assert resp.status_code == 200


class TestStatsPermissions:
    """统计端点仅管理员"""

    def test_student_cannot_access_dashboard(self, api_client, auth_headers):
        """学生 GET /api/stats/dashboard/ → 403"""
        resp = api_client.get("/api/stats/dashboard/", **auth_headers)
        assert resp.status_code == 403

    def test_admin_can_access_dashboard(self, api_client, admin_headers, db):
        """管理员 GET → 200"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        assert resp.status_code == 200

    def test_unauthenticated_dashboard(self, api_client, db):
        """未认证 → 403"""
        resp = api_client.get("/api/stats/dashboard/")
        assert resp.status_code == 403
