"""菜品、商家、用餐历史、推荐日志"""
from django.db import models


class Merchant(models.Model):
    """校内商家/档口"""
    id          = models.BigAutoField(primary_key=True)
    name        = models.CharField(max_length=128)
    location    = models.CharField(max_length=255, null=True)
    open_time   = models.CharField(max_length=64, null=True)
    phone       = models.CharField(max_length=20, null=True)
    description = models.TextField(null=True)
    is_active   = models.SmallIntegerField(default=1)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = "merchant"
        managed  = False


class Dish(models.Model):
    """菜品"""
    id            = models.BigAutoField(primary_key=True)
    merchant_id   = models.BigIntegerField()
    name          = models.CharField(max_length=128)
    category      = models.CharField(max_length=64, null=True)
    taste         = models.CharField(max_length=64, null=True)
    ingredients   = models.CharField(max_length=255, null=True)
    calorie       = models.IntegerField(null=True)
    protein_g     = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    fat_g         = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    carb_g        = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    price         = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    spicy_level   = models.SmallIntegerField(default=0)
    is_vegetarian = models.SmallIntegerField(default=0)
    description   = models.TextField(null=True)
    image_url     = models.CharField(max_length=255, null=True)
    is_active     = models.SmallIntegerField(default=1)
    created_at    = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = "dish"
        managed  = False


class MealHistory(models.Model):
    """用户用餐意图与记录：type='want'=想吃(意向), type='eaten'=已吃(实际)"""
    id       = models.BigAutoField(primary_key=True)
    user_id  = models.BigIntegerField()
    dish_id  = models.BigIntegerField()
    eaten_at = models.DateTimeField(auto_now_add=True)
    rating   = models.SmallIntegerField(null=True)
    feedback = models.CharField(max_length=255, null=True)
    type     = models.CharField(max_length=10, default="eaten")

    class Meta:
        db_table = "meal_history"
        managed  = False


class Recommendation(models.Model):
    """LLM 推荐日志，用于统计与调优"""
    id         = models.BigAutoField(primary_key=True)
    user_id    = models.BigIntegerField()
    dish_ids   = models.CharField(max_length=255)
    reason     = models.TextField(null=True)
    accepted   = models.SmallIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recommendation"
        managed  = False