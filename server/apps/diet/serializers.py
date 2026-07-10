from rest_framework import serializers
from .models import Dish, MealHistory, Merchant


class DishSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dish
        fields = "__all__"


class MenuDishSerializer(serializers.ModelSerializer):
    """菜单页轻量序列化器：只返回前端实际使用的 9 个字段，大幅减少数据传输"""
    class Meta:
        model = Dish
        fields = [
            "id", "name", "category", "taste",
            "calorie", "price", "spicy_level",
            "is_vegetarian", "merchant_id",
        ]


class MerchantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Merchant
        fields = "__all__"


class MealHistorySerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    dish_name = serializers.SerializerMethodField()
    dish_calorie = serializers.SerializerMethodField()
    dish_price = serializers.SerializerMethodField()

    class Meta:
        model = MealHistory
        fields = "__all__"

    def get_dish_name(self, obj):
        dish = Dish.objects.filter(id=obj.dish_id).first()
        return dish.name if dish else None

    def get_dish_calorie(self, obj):
        dish = Dish.objects.filter(id=obj.dish_id).first()
        return dish.calorie if dish else None

    def get_dish_price(self, obj):
        dish = Dish.objects.filter(id=obj.dish_id).first()
        return float(dish.price) if dish else None
