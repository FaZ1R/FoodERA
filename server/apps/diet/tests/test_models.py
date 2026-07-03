"""
维度5: 菜品/用餐模型测试
覆盖: Dish、Merchant、MealHistory、Recommendation 四种模型
"""
import pytest
from apps.diet.models import Dish, Merchant, MealHistory, Recommendation


class TestDishModel:
    """菜品模型"""

    def test_create_dish(self, db):
        m = Merchant.objects.create(name="测试档口", location="一食堂")
        d = Dish.objects.create(
            merchant_id=m.id, name="测试菜", category="荤菜",
            calorie=500, price=12.5, is_active=1,
        )
        assert d.id is not None
        assert d.is_active == 1

    def test_dish_inactive_default(self, db):
        """is_active 默认值为 1（新菜默认上架）"""
        m = Merchant.objects.create(name="测试窗口")
        d = Dish.objects.create(merchant_id=m.id, name="新菜", calorie=300, price=8)
        assert d.is_active == 1

    def test_dish_is_vegetarian_flag(self, db):
        m = Merchant.objects.create(name="素食窗口")
        d = Dish.objects.create(
            merchant_id=m.id, name="纯素沙拉", calorie=150, price=15, is_vegetarian=1
        )
        assert d.is_vegetarian == 1

    def test_dish_category_choices(self, db):
        m = Merchant.objects.create(name="通用窗口")
        categories = ["荤菜", "素菜", "汤品", "面食", "小吃"]
        for cat in categories:
            d = Dish.objects.create(merchant_id=m.id, name=f"cat_{cat}",
                                    category=cat, calorie=100, price=5)
            assert d.category == cat

    def test_dish_decimal_fields(self, db):
        m = Merchant.objects.create(name="价格测试")
        d = Dish.objects.create(
            merchant_id=m.id, name="测价菜", calorie=450.5,
            protein_g=25.3, fat_g=15.7, carb_g=50.1,
            price=12.88,
        )
        assert float(d.price) == 12.88
        assert float(d.protein_g) == 25.3

    def test_dish_str_contains_name(self, db):
        m = Merchant.objects.create(name="str档口")
        d = Dish.objects.create(merchant_id=m.id, name="酸辣土豆丝", calorie=200, price=8)
        assert "酸辣土豆丝" in str(d)


class TestMerchantModel:
    """商家模型"""

    def test_create_merchant(self, db):
        m = Merchant.objects.create(
            name="二食堂三楼",
            location="北校区",
            open_time="10:00-22:00",
        )
        assert m.id is not None
        assert m.is_active == 1  # 默认值

    def test_merchant_str(self, db):
        m = Merchant.objects.create(name="麦香园")
        assert "麦香园" in str(m)


class TestMealHistoryModel:
    """用餐历史模型"""

    def test_create_meal_history(self, db, student_user, sample_dishes):
        mh = MealHistory.objects.create(
            user_id=student_user.id,
            dish_id=sample_dishes[0].id,
            rating=4,
            feedback="味道不错",
        )
        assert mh.id is not None
        assert mh.user_id == student_user.id
        assert mh.dish_id == sample_dishes[0].id

    def test_meal_history_rating_range(self, db, student_user, sample_dishes):
        """评分 1-5"""
        for r in [1, 3, 5]:
            mh = MealHistory.objects.create(
                user_id=student_user.id, dish_id=sample_dishes[0].id, rating=r
            )
            assert mh.rating == r

    def test_meal_history_feedback_optional(self, db, student_user, sample_dishes):
        """feedback 可为空"""
        mh = MealHistory.objects.create(
            user_id=student_user.id, dish_id=sample_dishes[0].id, rating=3
        )
        assert mh.feedback is None or mh.feedback == ""

    def test_meal_history_user_filter(self, db, student_user, sample_dishes, meal_records):
        """按用户过滤用餐历史"""
        records = MealHistory.objects.filter(user_id=student_user.id)
        assert records.count() == 3

    def test_meal_history_no_records_for_other_user(self, db, admin_user, meal_records):
        """其他用户看不到该学生的记录"""
        records = MealHistory.objects.filter(user_id=admin_user.id)
        assert records.count() == 0


class TestRecommendationModel:
    """推荐记录模型"""

    def test_create_recommendation(self, db, student_user, sample_dishes):
        rec = Recommendation.objects.create(
            user_id=student_user.id,
            dish_ids="1,2,3",
            reason="为你推荐这三道菜",
        )
        assert rec.id is not None
        assert rec.accepted is None  # 默认未接受

    def test_recommendation_accepted_flag(self, db, student_user, sample_dishes):
        rec = Recommendation.objects.create(
            user_id=student_user.id,
            dish_ids="5,6",
            reason="测试推荐",
            accepted=1,
        )
        assert rec.accepted == 1

    def test_recommendation_dish_ids_format(self, db, student_user):
        """dish_ids 逗号分隔格式"""
        rec = Recommendation.objects.create(
            user_id=student_user.id,
            dish_ids="10,20,30",
            reason="逗号分隔测试",
        )
        ids = rec.dish_ids.split(",")
        assert ids == ["10", "20", "30"]
