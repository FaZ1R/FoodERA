"""
维度11: Diet API 视图测试
覆盖: 菜品 CRUD、用餐历史 CRUD、商家列表、分页
"""
import pytest
from apps.diet.models import Dish, MealHistory


class TestDishListAPI:
    """GET /api/diet/dishes/ — 菜品列表"""

    def test_list_all_active_dishes(self, api_client, auth_headers, sample_dishes):
        resp = api_client.get("/api/diet/dishes/", **auth_headers)
        assert resp.status_code == 200
        # 分页响应
        assert "results" in resp.data
        assert len(resp.data["results"]) == 4  # 4 道在售菜

    def test_list_pagination(self, api_client, auth_headers, sample_dishes):
        """分页信息完整"""
        resp = api_client.get("/api/diet/dishes/?page=1", **auth_headers)
        assert "count" in resp.data
        assert "next" in resp.data or resp.data["next"] is None
        assert "previous" in resp.data or resp.data["previous"] is None

    def test_list_dish_structure(self, api_client, auth_headers, sample_dishes):
        """菜品字段完整"""
        resp = api_client.get("/api/diet/dishes/", **auth_headers)
        dish = resp.data["results"][0]
        for field in ["id", "name", "category", "calorie", "price", "taste", "spicy_level",
                       "is_vegetarian", "merchant_id"]:
            assert field in dish, f"Missing field: {field}"

    def test_inactive_dishes_excluded(self, api_client, auth_headers, sample_dishes, db):
        """is_active=0 的菜品不出现在列表"""
        # 把第一道菜设为下架
        d = sample_dishes[0]
        d.is_active = 0
        d.save()
        resp = api_client.get("/api/diet/dishes/", **auth_headers)
        assert len(resp.data["results"]) == 3  # 只剩 3 道


class TestDishDetailAPI:
    """GET /api/diet/dishes/{id}/"""

    def test_get_single_dish(self, api_client, auth_headers, sample_dishes):
        resp = api_client.get(f"/api/diet/dishes/{sample_dishes[0].id}/", **auth_headers)
        assert resp.status_code == 200
        assert resp.data["name"] == sample_dishes[0].name

    def test_get_nonexistent_dish(self, api_client, auth_headers, db):
        resp = api_client.get("/api/diet/dishes/99999/", **auth_headers)
        assert resp.status_code == 404


class TestDishCreateAPI:
    """POST /api/diet/dishes/ — 管理员新增菜品"""

    def test_admin_create_dish(self, api_client, admin_headers, sample_dishes):
        resp = api_client.post("/api/diet/dishes/", {
            "name": "麻辣烫",
            "category": "小吃",
            "calorie": 450,
            "price": 16,
            "merchant_id": sample_dishes[0].merchant_id,
        }, format="json", **admin_headers)
        assert resp.status_code == 201
        assert Dish.objects.filter(name="麻辣烫").exists()

    def test_admin_create_with_all_fields(self, api_client, admin_headers, sample_dishes):
        """所有字段创建"""
        resp = api_client.post("/api/diet/dishes/", {
            "name": "全字段菜",
            "category": "荤菜",
            "taste": "麻辣",
            "ingredients": "牛肉,土豆,胡萝卜",
            "calorie": 550,
            "protein_g": 35,
            "fat_g": 22,
            "carb_g": 50,
            "price": 20,
            "spicy_level": 3,
            "is_vegetarian": 0,
            "description": "丰富食材，营养均衡",
            "merchant_id": sample_dishes[0].merchant_id,
        }, format="json", **admin_headers)
        assert resp.status_code == 201
        d = Dish.objects.get(name="全字段菜")
        assert d.protein_g == 35
        assert d.spicy_level == 3
        assert d.description == "丰富食材，营养均衡"


class TestDishUpdateAPI:
    """PUT /api/diet/dishes/{id}/ — 管理员修改菜品"""

    def test_admin_update_dish_name(self, api_client, admin_headers, sample_dishes):
        d = sample_dishes[0]
        resp = api_client.put(f"/api/diet/dishes/{d.id}/", {
            "name": "改名宫保鸡丁",
            "calorie": d.calorie,
            "price": d.price,
            "merchant_id": d.merchant_id,
        }, format="json", **admin_headers)
        assert resp.status_code == 200
        d.refresh_from_db()
        assert d.name == "改名宫保鸡丁"

    def test_admin_partial_update_via_patch(self, api_client, admin_headers, sample_dishes):
        d = sample_dishes[0]
        resp = api_client.patch(f"/api/diet/dishes/{d.id}/", {
            "price": 99.99,
        }, format="json", **admin_headers)
        assert resp.status_code == 200
        d.refresh_from_db()
        assert float(d.price) == 99.99


class TestDishDeleteAPI:
    """DELETE /api/diet/dishes/{id}/"""

    def test_admin_delete_dish(self, api_client, admin_headers, sample_dishes):
        d = sample_dishes[-1]
        resp = api_client.delete(f"/api/diet/dishes/{d.id}/", **admin_headers)
        assert resp.status_code == 204
        assert not Dish.objects.filter(id=d.id).exists()


class TestMealHistoryCRUD:
    """用餐历史 CRUD"""

    def test_list_own_history(self, api_client, auth_headers, meal_records):
        resp = api_client.get("/api/diet/history/", **auth_headers)
        assert resp.status_code == 200
        assert len(resp.data["results"]) == 3

    def test_create_history(self, api_client, auth_headers, sample_dishes):
        before = MealHistory.objects.count()
        resp = api_client.post("/api/diet/history/", {
            "dish_id": sample_dishes[0].id,
            "rating": 5,
            "feedback": "超级好吃！",
        }, format="json", **auth_headers)
        assert resp.status_code == 201
        assert MealHistory.objects.count() == before + 1

    def test_update_own_history(self, api_client, auth_headers, meal_records):
        mh = meal_records[0]
        resp = api_client.put(f"/api/diet/history/{mh.id}/", {
            "rating": 1,
            "feedback": "更新评价",
            "dish_id": mh.dish_id,
        }, format="json", **auth_headers)
        assert resp.status_code == 200
        mh.refresh_from_db()
        assert mh.rating == 1
        assert mh.feedback == "更新评价"

    def test_delete_own_history(self, api_client, auth_headers, meal_records):
        mh = meal_records[-1]
        resp = api_client.delete(f"/api/diet/history/{mh.id}/", **auth_headers)
        assert resp.status_code == 204
        assert not MealHistory.objects.filter(id=mh.id).exists()

    def test_cannot_delete_others_history(self, api_client, admin_headers, meal_records):
        """管理员尝试删除学生记录 → 404（因为 queryset 过滤了）"""
        resp = api_client.delete(f"/api/diet/history/{meal_records[0].id}/", **admin_headers)
        assert resp.status_code == 404


class TestMerchantAPI:
    """GET /api/diet/merchants/ — 商家列表（只读）"""

    def test_list_merchants(self, api_client, auth_headers, sample_dishes):
        resp = api_client.get("/api/diet/merchants/", **auth_headers)
        assert resp.status_code == 200
        assert len(resp.data["results"]) >= 1

    def test_merchant_detail(self, api_client, auth_headers, sample_dishes):
        mid = sample_dishes[0].merchant_id
        resp = api_client.get(f"/api/diet/merchants/{mid}/", **auth_headers)
        assert resp.status_code == 200
        assert resp.data["name"] == "测试食堂"

    def test_cannot_create_merchant(self, api_client, auth_headers):
        """MerchantViewSet 是只读的 → 405"""
        resp = api_client.post("/api/diet/merchants/", {
            "name": "非法商家",
        }, format="json", **auth_headers)
        assert resp.status_code in (405, 403)
