"""菜品浏览、历史记录 CRUD"""
from rest_framework.viewsets import ReadOnlyModelViewSet, ModelViewSet
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS
from .models import Dish, MealHistory, Merchant
from .serializers import DishSerializer, MealHistorySerializer, MerchantSerializer
from apps.rag.vector_store import DietVectorStore


class IsAdminOrReadOnly(IsAuthenticated):
    """
    自定义权限：所有已认证用户可读（GET/HEAD/OPTIONS），
    仅管理员可写（POST/PUT/PATCH/DELETE）。
    """
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        # 安全方法 → 所有人可调用
        if request.method in SAFE_METHODS:
            return True
        # 写操作 → 仅管理员
        return request.user.is_admin


class DishViewSet(ModelViewSet):
    """菜品接口：学生只读浏览，管理员可增删改查"""
    queryset = Dish.objects.filter(is_active=1).order_by("-id")
    serializer_class = DishSerializer
    permission_classes = [IsAdminOrReadOnly]


class MerchantViewSet(ReadOnlyModelViewSet):
    """商家列表（未来接入外部商家的入口）"""
    queryset = Merchant.objects.filter(is_active=1)
    serializer_class = MerchantSerializer


class MealHistoryViewSet(ModelViewSet):
    """用餐历史：学生只能看/写自己的，创建时同步更新 Chroma 历史向量"""
    serializer_class = MealHistorySerializer

    def get_queryset(self):
        return MealHistory.objects.filter(user_id=self.request.user.id).order_by("-eaten_at")

    def perform_create(self, serializer):
        """创建用餐记录时，同步写入 Chroma 历史向量库（供 RAG 召回用户偏好）"""
        instance = serializer.save(user_id=self.request.user.id)
        # 异步更新向量库（不阻塞请求）
        try:
            dish = Dish.objects.filter(id=instance.dish_id).first()
            if dish:
                DietVectorStore.instance().add_history(
                    user_id=self.request.user.id,
                    dish_name=dish.name,
                    feedback=instance.feedback or "",
                    rating=instance.rating or 0,
                )
        except Exception:
            pass  # Chroma 不可用时静默跳过，不影响主流程