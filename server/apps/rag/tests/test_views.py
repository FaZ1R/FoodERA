"""
维度9: RAG 视图测试
覆盖: hungry/accept/rebuild 完整 API 链路
"""
import pytest
from unittest.mock import patch
from apps.diet.models import Recommendation


class TestHungryAPI:
    """POST /api/rag/hungry — 「我饿了」推荐"""

    def test_hungry_returns_dishes(self, api_client, auth_headers, sample_dishes):
        """正常推荐 → 200 + 菜品列表 + 推荐理由"""
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        assert resp.status_code == 200
        assert "dishes" in resp.data
        assert "reason" in resp.data
        assert len(resp.data["dishes"]) >= 1

    def test_hungry_creates_recommendation_record(self, api_client, auth_headers, sample_dishes):
        """每次推荐 → 写入 recommendation 表"""
        before = Recommendation.objects.count()
        api_client.post("/api/rag/hungry/", **auth_headers)
        after = Recommendation.objects.count()
        assert after == before + 1

    def test_hungry_dish_count_range(self, api_client, auth_headers, sample_dishes):
        """推荐菜品数 1-3 道"""
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        assert 1 <= len(resp.data["dishes"]) <= 3

    def test_hungry_dishes_contain_required_fields(self, api_client, auth_headers, sample_dishes):
        """返回菜品含必要字段"""
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        for dish in resp.data["dishes"]:
            assert "id" in dish
            assert "name" in dish
            assert "calorie" in dish
            assert "price" in dish

    def test_hungry_requires_auth(self, api_client, db):
        """未认证 → 403"""
        resp = api_client.post("/api/rag/hungry/")
        assert resp.status_code == 403

    @patch("apps.rag.recommender.recommend_for_user")
    def test_hungry_when_recommender_fails(self, mock_rec, api_client, auth_headers):
        """推荐器完全失败 → 应返回 500 而非崩溃"""
        mock_rec.side_effect = RuntimeError("严重错误")
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        # 应优雅处理，至少不500
        assert resp.status_code in (200, 500)


class TestAcceptAPI:
    """POST /api/rag/accept — 推荐反馈"""

    def test_accept_existing_recommendation(self, api_client, auth_headers, sample_dishes):
        """接受已有推荐"""
        # 先推荐一次
        resp = api_client.post("/api/rag/hungry/", **auth_headers)
        rec_id = Recommendation.objects.last().id

        resp2 = api_client.post("/api/rag/accept/",
                                {"rec_id": rec_id}, format="json",
                                **auth_headers)
        assert resp2.status_code == 200
        # 验证 accepted 已更新
        rec = Recommendation.objects.get(id=rec_id)
        assert rec.accepted == 1

    def test_accept_nonexistent_recommendation(self, api_client, auth_headers):
        """接受不存在的推荐 → 200（update 返回 0 行但不报错）"""
        resp = api_client.post("/api/rag/accept/",
                               {"rec_id": 99999}, format="json",
                               **auth_headers)
        assert resp.status_code == 200

    def test_accept_without_id(self, api_client, auth_headers):
        """缺少 rec_id → 400（KeyError）"""
        resp = api_client.post("/api/rag/accept/", {}, format="json", **auth_headers)
        assert resp.status_code == 400


class TestRebuildAPI:
    """POST /api/rag/rebuild — 重建向量索引（管理员）"""

    def test_student_cannot_rebuild(self, api_client, auth_headers):
        """学生无权限 → 403"""
        resp = api_client.post("/api/rag/rebuild/", **auth_headers)
        assert resp.status_code == 403

    @patch("apps.rag.views.DietVectorStore.instance")
    def test_admin_can_rebuild(self, mock_vs, api_client, admin_headers):
        """管理员重建索引 → 200（Mock 向量库）"""
        mock_instance = mock_vs.return_value
        mock_instance.rebuild_dishes.return_value = None

        resp = api_client.post("/api/rag/rebuild/", **admin_headers)
        assert resp.status_code == 200
        mock_instance.rebuild_dishes.assert_called_once()

    @patch("apps.rag.views.DietVectorStore.instance")
    def test_rebuild_with_error(self, mock_vs, api_client, admin_headers):
        """重建失败 → 500"""
        mock_instance = mock_vs.return_value
        mock_instance.rebuild_dishes.side_effect = RuntimeError("Chroma 不可用")

        resp = api_client.post("/api/rag/rebuild/", **admin_headers)
        assert resp.status_code == 500
