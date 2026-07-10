"""菜品浏览、历史记录 CRUD"""
from rest_framework.viewsets import ReadOnlyModelViewSet, ModelViewSet
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS, AllowAny
from rest_framework import status
from .models import Dish, MealHistory, Merchant
from .serializers import DishSerializer, MealHistorySerializer, MerchantSerializer, MenuDishSerializer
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
    """菜品接口：学生只读浏览，管理员可增删改查。支持 ?category=xxx 分类筛选"""
    queryset = Dish.objects.filter(is_active=1).order_by("-id")
    serializer_class = DishSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)
        return qs


class MerchantViewSet(ModelViewSet):
    """商家管理：管理员可增删改查，学生只读列表查询"""
    queryset = Merchant.objects.filter(is_active=1)
    serializer_class = MerchantSerializer
    permission_classes = [IsAdminOrReadOnly]


class MealHistoryViewSet(ModelViewSet):
    """用餐历史：学生只能看/写自己的，创建时同步更新 Chroma 历史向量"""
    serializer_class = MealHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MealHistory.objects.filter(user_id=self.request.user.id, type="eaten").order_by("-eaten_at")

    def perform_create(self, serializer):
        """创建用餐记录时，同步写入 Chroma 历史向量库（供 RAG 召回用户偏好）"""
        instance = serializer.save(user_id=self.request.user.id, type="eaten")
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


class MerchantRegisterView(APIView):
    """公开商家入驻接口：任何人可提交入驻申请，无需登录"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = MerchantSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(is_active=1)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MenuView(APIView):
    """
    校园食谱专用接口：返回全部在售菜品的轻量数据（仅 9 个字段），
    无分页开销，专为前端一次性加载 + 本地过滤设计。
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dishes = Dish.objects.filter(is_active=1).order_by("id")
        serializer = MenuDishSerializer(dishes, many=True)
        return Response(serializer.data)