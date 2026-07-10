from rest_framework.routers import DefaultRouter
from .views import PostViewSet

router = DefaultRouter(trailing_slash='/?')
router.register("posts", PostViewSet, basename="post")
urlpatterns = router.urls
