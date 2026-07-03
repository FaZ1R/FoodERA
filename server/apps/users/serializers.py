"""
用户模块序列化器 —— 处理请求数据的校验与序列化
"""
from rest_framework import serializers
from .models import User


class RegisterSerializer(serializers.Serializer):
    """学生注册表单校验"""
    username = serializers.CharField(min_length=3, max_length=64, help_text="学号/账号")
    password = serializers.CharField(min_length=6, max_length=128, write_only=True, help_text="密码")
    nickname = serializers.CharField(max_length=64, required=False, allow_blank=True, help_text="昵称")
    gender = serializers.IntegerField(default=0, min_value=0, max_value=2, help_text="0=未知 1=男 2=女")
    height_cm = serializers.IntegerField(required=False, allow_null=True, min_value=100, max_value=250, help_text="身高(cm)")
    weight_kg = serializers.DecimalField(required=False, allow_null=True, min_value=0, max_digits=5, decimal_places=2, help_text="体重(kg)")
    allergy = serializers.CharField(max_length=255, required=False, allow_blank=True, help_text="过敏原")
    taste_prefer = serializers.CharField(max_length=255, required=False, allow_blank=True, help_text="口味偏好")
    health_goal = serializers.CharField(max_length=64, required=False, allow_blank=True, help_text="减脂/增肌/普通")

    def validate_username(self, value):
        """检查账号是否已存在"""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("账号已存在")
        return value


class LoginSerializer(serializers.Serializer):
    """登录表单校验"""
    username = serializers.CharField(min_length=1, max_length=64, help_text="学号/账号")
    password = serializers.CharField(min_length=1, max_length=128, help_text="密码")


class ProfileSerializer(serializers.Serializer):
    """用户资料读写 —— 仅允许更新非敏感字段"""
    nickname = serializers.CharField(max_length=64, required=False, allow_blank=True, help_text="昵称")
    gender = serializers.IntegerField(required=False, min_value=0, max_value=2, help_text="0=未知 1=男 2=女")
    height_cm = serializers.IntegerField(required=False, allow_null=True, min_value=100, max_value=250, help_text="身高(cm)")
    weight_kg = serializers.DecimalField(required=False, allow_null=True, min_value=0, max_digits=5, decimal_places=2, help_text="体重(kg)")
    allergy = serializers.CharField(max_length=255, required=False, allow_blank=True, help_text="过敏原")
    taste_prefer = serializers.CharField(max_length=255, required=False, allow_blank=True, help_text="口味偏好")
    health_goal = serializers.CharField(max_length=64, required=False, allow_blank=True, help_text="减脂/增肌/普通")
