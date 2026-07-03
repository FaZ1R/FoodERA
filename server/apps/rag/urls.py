from django.urls import re_path
from .views import HungryView, AcceptView, RebuildIndexView

urlpatterns = [
    re_path(r"^hungry/?$",  HungryView.as_view()),
    re_path(r"^accept/?$",  AcceptView.as_view()),
    re_path(r"^rebuild/?$", RebuildIndexView.as_view()),
]