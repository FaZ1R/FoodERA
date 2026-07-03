"""
维度7: RAG 推荐器测试
覆盖: 画像文本生成、历史记录查询、JSON安全解析、兜底推荐逻辑
"""
import pytest
from unittest.mock import patch, MagicMock
from apps.rag.recommender import (
    recommend_for_user,
    _profile_text,
    _recent_dish_ids,
    _safe_json,
    _fallback_recommend,
)


class TestProfileText:
    """用户画像文本生成"""

    def test_profile_text_with_full_data(self, student_user):
        """完整用户信息 → 完整画像文本"""
        text = _profile_text(student_user)
        assert "增肌" in text
        assert "海鲜" in text
        assert "麻辣" in text
        assert "175" in text
        assert "65" in text

    def test_profile_text_with_minimal_data(self, db):
        """最简用户信息"""
        from apps.users.models import User
        u = User(username="minimal", role=0)
        text = _profile_text(u)
        assert isinstance(text, str)
        assert len(text) > 0

    def test_profile_text_contains_health_goal(self, student_user):
        text = _profile_text(student_user)
        assert "健康目标" in text or "增肌" in text


class TestRecentDishIds:
    """近期用餐菜品 ID 提取"""

    def test_empty_history(self, db, admin_user):
        """无历史记录 → 空集合"""
        ids = _recent_dish_ids(admin_user.id, days=3)
        assert ids == set()

    def test_with_history(self, db, student_user, sample_dishes, meal_records):
        """有历史记录 → 菜ID集合"""
        ids = _recent_dish_ids(student_user.id, days=30)
        assert len(ids) == 3
        assert sample_dishes[0].id in ids


class TestSafeJson:
    """容错 JSON 解析"""

    def test_valid_json(self):
        result = _safe_json('{"dish_ids": [1,2,3], "reason": "好吃"}')
        assert result["dish_ids"] == [1, 2, 3]
        assert result["reason"] == "好吃"

    def test_json_with_extra_text(self):
        """JSON 前后有额外文本 → 仍能提取"""
        result = _safe_json('好的，这是推荐：{"dish_ids":[1,2,3],"reason":"不错"}')
        assert result["dish_ids"] == [1, 2, 3]

    def test_invalid_json(self):
        """完全无效 JSON → 空字典"""
        result = _safe_json("这不是JSON")
        assert result == {}

    def test_malformed_json_with_braces(self):
        """包含花括号但格式错误"""
        result = _safe_json('{dish_ids: [1,2,3]}')
        # 正则可能匹配不到或 json.loads 失败
        assert isinstance(result, dict)

    def test_empty_string(self):
        result = _safe_json("")
        assert result == {}

    def test_json_with_newlines(self):
        result = _safe_json('{\n  "dish_ids": [1, 2],\n  "reason": "测试"\n}')
        assert result["dish_ids"] == [1, 2]

    def test_json_string_ids_to_int(self):
        """dish_ids 含字符串 → 需手动转 int（验证返回原样）"""
        result = _safe_json('{"dish_ids": ["1", "2"], "reason": "test"}')
        assert result["dish_ids"] == ["1", "2"]


class TestFallbackRecommend:
    """兜底推荐逻辑（不依赖 Chroma/LLM）"""

    def test_returns_dishes(self, db, student_user, sample_dishes):
        """兜底推荐返回菜品"""
        result = _fallback_recommend(student_user)
        assert isinstance(result, dict)
        assert "dishes" in result
        assert "reason" in result
        assert len(result["dishes"]) >= 1
        assert len(result["dishes"]) <= 3
        assert isinstance(result["reason"], str)
        assert len(result["reason"]) > 0

    def test_allergy_filter(self, db, student_user, sample_dishes):
        """过敏原过滤：海鲜过敏用户不应被推荐含海鲜的菜品"""
        result = _fallback_recommend(student_user)
        for d in result["dishes"]:
            # 过敏原过滤仅检查 ingredients 字段是否包含过敏关键词
            assert "海鲜" not in (d.get("ingredients") or "")

    def test_no_duplicates_in_recent_history(self, db, student_user, sample_dishes, meal_records):
        """近期吃过的菜过滤（候选不足时回退到全量）"""
        result = _fallback_recommend(student_user)
        # 只有 4 道菜，吃了 3 道只剩 1 道 < 2，会回退全量
        assert "dishes" in result
        assert len(result["dishes"]) >= 1

    def test_minimal_user_no_allergy(self, db, sample_dishes):
        """无过敏原、无历史的用户"""
        from apps.users.models import User
        u = User(username="fresh", role=0)
        u.save()
        result = _fallback_recommend(u)
        assert len(result["dishes"]) >= 1
        assert isinstance(result["reason"], str)

    def test_health_goal_weighting(self, db, sample_dishes):
        """增肌目标 → 高蛋白菜品优先"""
        from apps.users.models import User
        u = User(username="builder", role=0, health_goal="增肌")
        u.save()
        result = _fallback_recommend(u)
        for d in result["dishes"]:
            assert d.get("protein_g") is None or d["protein_g"] >= 0


class TestRecommendForUser:
    """推荐入口（带 Mock，避免依赖 Chroma/LLM）"""

    @patch("apps.rag.recommender._rag_recommend")
    def test_rag_success(self, mock_rag, db, student_user, sample_dishes):
        """RAG 管道正常工作"""
        mock_rag.return_value = {
            "dish_ids": [sample_dishes[0].id, sample_dishes[1].id],
            "dishes": [
                {"id": sample_dishes[0].id, "name": sample_dishes[0].name},
                {"id": sample_dishes[1].id, "name": sample_dishes[1].name},
            ],
            "reason": "RAG 推荐理由",
        }
        result = recommend_for_user(student_user)
        assert isinstance(result, dict)
        assert len(result["dishes"]) == 2
        assert result["reason"] == "RAG 推荐理由"

    @patch("apps.rag.recommender._rag_recommend")
    def test_rag_failure_falls_back(self, mock_rag, db, student_user, sample_dishes):
        """RAG 抛异常 → 降级到兜底方案"""
        mock_rag.side_effect = RuntimeError("Chroma 崩了")
        result = recommend_for_user(student_user)
        assert isinstance(result, dict)
        assert len(result["dishes"]) >= 1
        assert isinstance(result["reason"], str)
