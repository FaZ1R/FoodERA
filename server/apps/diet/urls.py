from rest_framework.routers import DefaultRouter
from .views import DishViewSet, MealHistoryViewSet, MerchantViewSet

router = DefaultRouter(trailing_slash='/?')
router.register("dishes",    DishViewSet,        basename="dish")
router.register("merchants", MerchantViewSet,    basename="merchant")
router.register("history",   MealHistoryViewSet, basename="history")
urlpatterns = router.urls