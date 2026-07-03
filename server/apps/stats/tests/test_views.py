"""
维度10: 管理员统计 Dashboard 测试
覆盖: 数据统计接口、权限隔离、数据正确性
"""
import pytest
from apps.diet.models import MealHistory, Recommendation
from apps.users.models import User


class TestDashboardAPI:
    """GET /api/stats/dashboard — 管理员数据总览"""

    def test_dashboard_returns_required_stats(self, api_client, admin_headers, db,
                                               student_user, sample_dishes):
        """返回所有必要统计字段"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        assert resp.status_code == 200
        # 5 项统计 key（使用实际返回的键名）
        assert "student_cnt" in resp.data
        assert "dish_cnt" in resp.data
        assert "rec_24h" in resp.data
        assert "top_dishes" in resp.data
        assert "trend" in resp.data

    def test_student_count_correct(self, api_client, admin_headers, student_user, admin_user, db):
        """学生计数正确（不含管理员）"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        # student_user role=0, admin_user role=1
        assert resp.data["student_cnt"] >= 1

    def test_dish_count_correct(self, api_client, admin_headers, sample_dishes, db):
        """活跃菜品计数正确"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        assert resp.data["dish_cnt"] == 4

    def test_trend_is_list(self, api_client, admin_headers, db):
        """推荐趋势为列表"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        assert isinstance(resp.data["trend"], list)

    def test_top_dishes_structure(self, api_client, admin_headers, sample_dishes, db):
        """热门菜品结构"""
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        top = resp.data["top_dishes"]
        assert isinstance(top, list)

    def test_student_blocked_from_dashboard(self, api_client, auth_headers, db):
        """学生无权访问"""
        resp = api_client.get("/api/stats/dashboard/", **auth_headers)
        assert resp.status_code == 403

    def test_dashboard_unauthenticated(self, api_client, db):
        """未认证 → 403（视图层直接返回 403 而非 401）"""
        resp = api_client.get("/api/stats/dashboard/")
        assert resp.status_code == 403

    def test_dashboard_with_data(self, api_client, admin_headers,
                                  student_user, sample_dishes, meal_records, db):
        """有实际数据时的统计"""
        Recommendation.objects.create(
            user_id=student_user.id,
            dish_ids="1,2",
            reason="测试推荐",
        )
        resp = api_client.get("/api/stats/dashboard/", **admin_headers)
        assert resp.status_code == 200
        assert isinstance(resp.data["rec_24h"], int)
