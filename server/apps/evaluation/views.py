"""
评价/调研 API 视图
"""
from datetime import datetime, timedelta
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import connection
from django.contrib.auth import get_user_model
from .models import Evaluation
from .serializers import RatingSerializer, SurveySerializer

User = get_user_model()


class PopupView(APIView):
    """GET /api/eval/popup/ — 检查是否应弹出评价弹窗"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        now = datetime.now()

        # 1. 用餐记录数
        with connection.cursor() as c:
            c.execute("SELECT COUNT(1) FROM meal_history WHERE user_id = %s", [user.id])
            meal_count = c.fetchone()[0]

        # 2. 最近一次评价
        last_eval = (
            Evaluation.objects.filter(user_id=user.id)
            .order_by("-created_at")
            .first()
        )

        # 3. 最近一次弹窗时间（通过 evaluation 表推断）
        need_popup = False
        days_since_last = 999

        if last_eval:
            days_since_last = (now - last_eval.created_at.replace(tzinfo=None)).days

        # 触发条件：>=3条用餐记录，且 7 天内未评价
        if meal_count >= 3 and days_since_last >= 7:
            need_popup = True

        return Response({
            "need_popup": need_popup,
            "meal_count": meal_count,
            "days_since_last_eval": days_since_last,
        })


class RatingView(APIView):
    """POST /api/eval/rating/ — 快速评分（弹窗中直接打分）"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = RatingSerializer(data=request.data)
        if not s.is_valid():
            return Response({"msg": "参数错误", "errors": s.errors}, status=400)

        Evaluation.objects.create(
            user_id=request.user.id,
            rating=s.validated_data["rating"],
            feedback=s.validated_data.get("feedback", ""),
            is_survey=0,
            credits=5,  # 快速评分送 5 积分
        )
        return Response({"msg": "感谢你的评分！", "credits_earned": 5})


class SurveyView(APIView):
    """POST /api/eval/survey/ — 提交详细问卷"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = SurveySerializer(data=request.data)
        if not s.is_valid():
            return Response({"msg": "参数错误", "errors": s.errors}, status=400)

        import json
        # 问卷所有字段打包为 JSON 存入 feedback
        survey_data = {k: v for k, v in s.validated_data.items() if k != "rating"}
        Evaluation.objects.create(
            user_id=request.user.id,
            rating=s.validated_data["rating"],
            feedback=json.dumps(survey_data, ensure_ascii=False),
            is_survey=1,
            credits=30,  # 完成问卷送 30 积分
        )
        return Response({"msg": "问卷已提交！感谢你的宝贵意见。", "credits_earned": 30})


class RewardView(APIView):
    """GET /api/eval/reward/ — 查询累计积分"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.db.models import Sum
        total = (
            Evaluation.objects.filter(user_id=request.user.id)
            .aggregate(s=Sum("credits"))["s"]
            or 0
        )
        eval_count = Evaluation.objects.filter(user_id=request.user.id).count()
        return Response({"total_credits": total, "eval_count": eval_count})


class AdminEvalListView(APIView):
    """GET /api/eval/admin/ —— 管理员查看所有用户评价"""

    def get(self, request):
        if not getattr(request.user, 'is_admin', False):
            return Response({"msg": "无权限"}, status=403)

        evals = (
            Evaluation.objects
            .select_related()  # no FK to leverage
            .order_by("-created_at")
        )

        rows = []
        for e in evals:
            row = {
                "id": e.id,
                "user_id": e.user_id,
                "rating": e.rating,
                "feedback": e.feedback,
                "is_survey": e.is_survey,
                "credits": e.credits,
                "created_at": e.created_at.strftime("%Y-%m-%d %H:%M") if e.created_at else None,
            }
            # 尝试获取用户名
            try:
                u = User.objects.get(id=e.user_id)
                row["username"] = u.username
                row["nickname"] = getattr(u, 'nickname', None) or u.username
            except User.DoesNotExist:
                row["username"] = f"用户#{e.user_id}"
                row["nickname"] = row["username"]
            rows.append(row)

        return Response({
            "count": len(rows),
            "results": rows,
        })