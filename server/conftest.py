"""
pytest 全局配置 — 测试数据库初始化 + 公共 fixture

核心策略:
 - managed=False 的模型在测试中临时设为 managed=True，由 Django 自动建表
 - 使用 pytest-django 的 django_db_modify_db_settings 钩子确保在数据库创建前生效
 - 种子数据通过 fixture 注入，每次测试独立隔离
 - 向量库全局 Mock，迫使推荐走 DB 兜底路径，避免发起真实 LLM HTTP 请求
"""
import pytest


@pytest.fixture(scope="session")
def django_db_modify_db_settings():
    """
    pytest-django 钩子：在创建测试数据库之前执行。
    将 managed=False 的模型临时设为 managed=True，让 Django 自动建表。
    """
    from django.apps import apps
    for model in apps.get_models():
        app_label = model._meta.app_label
        if app_label in ("users", "diet", "rag", "stats"):
            model._meta.managed = True


@pytest.fixture(autouse=True)
def mock_vector_store():
    """自动 Mock DietVectorStore.instance，迫使推荐走 DB 兜底路径，不发起真实 LLM 请求"""
    from unittest.mock import patch
    with patch("apps.rag.recommender.DietVectorStore.instance",
               side_effect=RuntimeError("测试环境不加载向量库")):
        yield


@pytest.fixture
def student_user(db):
    """创建一个标准学生用户（增肌目标、对海鲜过敏）"""
    from apps.users.models import User
    u = User(
        username="test_stu",
        nickname="测试学生",
        role=User.ROLE_STUDENT,
        gender=1,
        height_cm=175,
        weight_kg=65,
        allergy="海鲜",
        taste_prefer="麻辣",
        health_goal="增肌",
    )
    u.set_password("pass123456")
    u.save()
    return u


@pytest.fixture
def admin_user(db):
    """创建一个管理员用户"""
    from apps.users.models import User
    u = User(
        username="test_admin",
        nickname="测试管理员",
        role=User.ROLE_ADMIN,
    )
    u.set_password("admin123456")
    u.save()
    return u


@pytest.fixture
def auth_token(student_user):
    """为学生用户生成 JWT token"""
    from apps.users.auth import make_token
    return make_token(student_user)


@pytest.fixture
def admin_token(admin_user):
    """为管理员用户生成 JWT token"""
    from apps.users.auth import make_token
    return make_token(admin_user)


@pytest.fixture
def auth_headers(auth_token):
    """返回携带学生 token 的请求头"""
    return {"HTTP_AUTHORIZATION": f"Bearer {auth_token}"}


@pytest.fixture
def admin_headers(admin_token):
    """返回携带管理员 token 的请求头"""
    return {"HTTP_AUTHORIZATION": f"Bearer {admin_token}"}


@pytest.fixture
def sample_dishes(db):
    """创建 4 道测试菜品"""
    from apps.diet.models import Dish, Merchant
    m = Merchant.objects.create(
        name="测试食堂",
        location="测试校区",
        open_time="06:00-21:00",
        is_active=1,
    )
    dishes = [
        Dish(merchant_id=m.id, name="宫保鸡丁", category="荤菜", taste="麻辣",
             ingredients="鸡肉,花生", calorie=550, protein_g=30, fat_g=25,
             carb_g=45, price=15.00, spicy_level=3, is_vegetarian=0,
             description="经典川菜"),
        Dish(merchant_id=m.id, name="番茄炒蛋", category="素菜", taste="清淡",
             ingredients="番茄,鸡蛋", calorie=200, protein_g=12, fat_g=10,
             carb_g=18, price=10.00, spicy_level=0, is_vegetarian=1,
             description="家常经典"),
        Dish(merchant_id=m.id, name="红烧牛肉面", category="面食", taste="咸鲜",
             ingredients="牛肉,面条", calorie=680, protein_g=35, fat_g=28,
             carb_g=70, price=18.00, spicy_level=2, is_vegetarian=0,
             description="大块牛肉"),
        Dish(merchant_id=m.id, name="清蒸鲈鱼", category="荤菜", taste="清淡",
             ingredients="鲈鱼,葱姜", calorie=300, protein_g=40, fat_g=8,
             carb_g=5, price=22.00, spicy_level=0, is_vegetarian=0,
             description="鲜嫩不腥"),
    ]
    Dish.objects.bulk_create(dishes)
    return list(Dish.objects.all())


@pytest.fixture
def meal_records(db, student_user, sample_dishes):
    """为学生创建 3 条用餐历史"""
    from apps.diet.models import MealHistory
    history = [
        MealHistory(user_id=student_user.id, dish_id=sample_dishes[0].id, rating=4, feedback="好吃"),
        MealHistory(user_id=student_user.id, dish_id=sample_dishes[1].id, rating=3, feedback="一般"),
        MealHistory(user_id=student_user.id, dish_id=sample_dishes[2].id, rating=5, feedback="超赞"),
    ]
    MealHistory.objects.bulk_create(history)
    return list(MealHistory.objects.all())


@pytest.fixture
def api_client():
    """返回 DRF APIClient 实例"""
    from rest_framework.test import APIClient
    return APIClient()
