"""RAG 相关 API"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.diet.models import Recommendation
from .recommender import recommend_for_user
from .vector_store import DietVectorStore


class HungryView(APIView):
    """POST /api/rag/hungry —— "我饿了"一键推荐"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        budget_mode = request.data.get("budget_mode", False)
        max_price  = request.data.get("max_price")
        if budget_mode and max_price is not None:
            max_price = float(max_price)
        else:
            max_price = None
        result = recommend_for_user(request.user, max_price=max_price)
        return Response(result)


class AcceptView(APIView):
    """POST /api/rag/accept —— 用户对最近一次推荐给出反馈"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        rec_id = request.data.get("rec_id")
        if rec_id is None:
            return Response({"msg": "缺少 rec_id"}, status=400)
        accepted = int(request.data.get("accepted", 1))
        Recommendation.objects.filter(id=rec_id, user_id=request.user.id).update(accepted=accepted)
        return Response({"msg": "ok"})


class RebuildIndexView(APIView):
    """POST /api/rag/rebuild —— 管理员重建向量索引"""

    def post(self, request):
        if not request.user.is_admin:
            return Response({"msg": "无权限"}, status=403)
        try:
            n = DietVectorStore.instance().rebuild_dishes()
            return Response({"msg": f"已重建 {n} 条菜品向量"})
        except Exception as e:
            return Response({"msg": str(e)}, status=500)