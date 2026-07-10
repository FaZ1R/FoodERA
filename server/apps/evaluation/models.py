"""
评价/调研模型 — 用户对平台体验的评价记录
"""
from django.db import models


class Evaluation(models.Model):
    """用户评价表"""
    id          = models.BigAutoField(primary_key=True)
    user_id     = models.BigIntegerField()
    rating      = models.SmallIntegerField(null=True, help_text="星级评分 1-5")
    feedback    = models.TextField(null=True, help_text="详细反馈/问卷答案 JSON")
    is_survey   = models.SmallIntegerField(default=0, help_text="0=快速评分 1=完成问卷")
    credits     = models.IntegerField(default=0, help_text="本次获得积分")
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "evaluation"
        managed  = False