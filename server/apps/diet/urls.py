from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import DishViewSet, MealHistoryViewSet, MerchantViewSet, MerchantRegisterView, MenuView

router = DefaultRouter(trailing_slash='/?')
router.register("dishes",    DishViewSet,        basename="dish")
router.register("merchants", MerchantViewSet,    basename="merchant")
router.register("history",   MealHistoryViewSet, basename="history")
urlpatterns = router.urls + [
    path("merchant/register/", MerchantRegisterView.as_view(), name="merchant-register"),
    path("menu/", MenuView.as_view(), name="menu"),
]