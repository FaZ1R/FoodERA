"""
评价模块序列化器
"""
from rest_framework import serializers


class RatingSerializer(serializers.Serializer):
    """快速评分"""
    rating = serializers.IntegerField(min_value=1, max_value=5, help_text="星级 1-5")
    feedback = serializers.CharField(max_length=500, required=False, allow_blank=True, help_text="一句话反馈")


class SurveySerializer(serializers.Serializer):
    """详细问卷"""
    rating = serializers.IntegerField(min_value=1, max_value=5, help_text="综合评分")
    # 问卷题目
    q1_match = serializers.IntegerField(min_value=1, max_value=5, required=False, help_text="推荐菜品是否符合口味")
    q2_variety = serializers.IntegerField(min_value=1, max_value=5, required=False, help_text="菜品种类是否丰富")
    q3_ui = serializers.IntegerField(min_value=1, max_value=5, required=False, help_text="界面体验是否良好")
    q4_speed = serializers.IntegerField(min_value=1, max_value=5, required=False, help_text="响应速度是否满意")
    q5_willing = serializers.IntegerField(min_value=1, max_value=5, required=False, help_text="是否愿意推荐给同学")
    suggestion = serializers.CharField(max_length=1000, required=False, allow_blank=True, help_text="意见建议")