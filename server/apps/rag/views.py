"""RAG 相关 API"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.diet.models import Dish, MealHistory, Recommendation
from .recommender import recommend_for_user, generate_plan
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


class PlanView(APIView):
    """GET /api/rag/plan —— 基于用户资料生成个人定制计划"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plan = generate_plan(request.user)
        return Response(plan)


class WantView(APIView):
    """POST /api/rag/want —— 用户标记"想吃"某道菜（意向，不入去重）"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        dish_id = request.data.get("dish_id")
        if dish_id is None:
            return Response({"msg": "缺少 dish_id"}, status=400)
        try:
            dish_id = int(dish_id)
        except (ValueError, TypeError):
            return Response({"msg": "dish_id 无效"}, status=400)

        dish = Dish.objects.filter(id=dish_id, is_active=1).first()
        if not dish:
            return Response({"msg": "菜品不存在"}, status=404)

        # 写入用餐历史（type=want 表示意向，不参与去重）
        MealHistory.objects.create(
            user_id=request.user.id,
            dish_id=dish_id,
            rating=5,
            feedback="想吃",
            type="want",
        )

        # 写入 Chroma 历史向量库，影响后续 AI 推荐
        try:
            DietVectorStore.instance().add_history(
                user_id=request.user.id,
                dish_name=dish.name,
                feedback="想吃，主动标记为偏好菜品",
                rating=5,
                htype="want",
            )
        except Exception:
            pass

        return Response({"msg": f"已标记「{dish.name}」为想吃", "dish_name": dish.name})


class EatenView(APIView):
    """POST /api/rag/eaten/ 标记已吃 | DELETE /api/rag/eaten/ 取消记录"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        dish_id = request.data.get("dish_id")
        if dish_id is None:
            return Response({"msg": "缺少 dish_id"}, status=400)
        try:
            dish_id = int(dish_id)
        except (ValueError, TypeError):
            return Response({"msg": "dish_id 无效"}, status=400)

        dish = Dish.objects.filter(id=dish_id, is_active=1).first()
        if not dish:
            return Response({"msg": "菜品不存在"}, status=404)

        # 检查是否已标记过（幂等）
        if MealHistory.objects.filter(user_id=request.user.id, dish_id=dish_id, type="eaten").exists():
            return Response({"msg": f"「{dish.name}」已记录过了", "dish_name": dish.name})

        MealHistory.objects.create(
            user_id=request.user.id,
            dish_id=dish_id,
            rating=4,
            feedback="已吃",
            type="eaten",
        )

        try:
            DietVectorStore.instance().add_history(
                user_id=request.user.id,
                dish_name=dish.name,
                feedback="已实际用餐，记录在案",
                rating=4,
                htype="eaten",
            )
        except Exception:
            pass

        return Response({"msg": f"已记录「{dish.name}」为已用餐", "dish_name": dish.name})

    def delete(self, request):
        """取消已吃记录"""
        dish_id = request.query_params.get("dish_id") or request.data.get("dish_id")
        if dish_id is None:
            return Response({"msg": "缺少 dish_id"}, status=400)
        try:
            dish_id = int(dish_id)
        except (ValueError, TypeError):
            return Response({"msg": "dish_id 无效"}, status=400)

        deleted, _ = MealHistory.objects.filter(
            user_id=request.user.id, dish_id=dish_id, type="eaten"
        ).delete()

        if deleted == 0:
            return Response({"msg": "没有找到对应的用餐记录"}, status=404)

        dish = Dish.objects.filter(id=dish_id).first()
        name = dish.name if dish else f"菜品#{dish_id}"
        return Response({"msg": f"已取消「{name}」的用餐记录"})


class SwapView(APIView):
    """POST /api/rag/swap/ —— 换掉推荐结果中的某道菜，仅替换该菜品"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        rec_id = request.data.get("rec_id")
        old_dish_id = request.data.get("old_dish_id")
        if rec_id is None or old_dish_id is None:
            return Response({"msg": "缺少 rec_id 或 old_dish_id"}, status=400)

        try:
            rec = Recommendation.objects.get(id=rec_id, user_id=request.user.id)
        except Recommendation.DoesNotExist:
            return Response({"msg": "推荐记录不存在"}, status=404)

        # 当前推荐中的 dish_ids
        current_ids = [int(x) for x in rec.dish_ids.split(",") if x.strip()]
        if old_dish_id not in current_ids:
            return Response({"msg": "该菜品不在本次推荐中"}, status=400)

        # 排除已推荐的和最近 3 天**实际吃过**的（想吃不参与去重）
        from datetime import datetime, timedelta
        cutoff = datetime.now() - timedelta(days=3)
        recent_eaten = set(
            MealHistory.objects
            .filter(user_id=request.user.id, eaten_at__gte=cutoff, type="eaten")
            .values_list("dish_id", flat=True)
        )
        exclude_ids = set(current_ids) | recent_eaten

        candidates = list(Dish.objects.filter(is_active=1).exclude(id__in=exclude_ids))

        # 过敏原过滤
        user = request.user
        if user.allergy:
            parts = [a.strip() for a in user.allergy.replace("，", ",").split(",") if a.strip()]
            for part in parts:
                candidates = [d for d in candidates if part not in (d.ingredients or "")]

        if not candidates:
            # 放宽限制：不再排除近期吃过
            candidates = list(Dish.objects.filter(is_active=1).exclude(id__in=set(current_ids)))

        if not candidates:
            return Response({"msg": "暂时没有可替换的菜品"}, status=404)

        # 选一个替换菜
        new_dish = random.choice(candidates)

        # 更新推荐记录
        new_ids = [new_dish.id if x == old_dish_id else x for x in current_ids]
        rec.dish_ids = ",".join(str(i) for i in new_ids)
        rec.save(update_fields=["dish_ids"])

        return Response({
            "dish": {
                "id": new_dish.id,
                "name": new_dish.name,
                "price": float(new_dish.price or 0),
                "calorie": new_dish.calorie,
                "description": new_dish.description or "",
                "merchant_id": new_dish.merchant_id,
            }
        })