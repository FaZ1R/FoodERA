from django.urls import re_path
from .views import HungryView, AcceptView, RebuildIndexView, PlanView, WantView, SwapView, EatenView

urlpatterns = [
    re_path(r"^hungry/?$",  HungryView.as_view()),
    re_path(r"^accept/?$",  AcceptView.as_view()),
    re_path(r"^rebuild/?$", RebuildIndexView.as_view()),
    re_path(r"^plan/?$",    PlanView.as_view()),
    re_path(r"^want/?$",    WantView.as_view()),
    re_path(r"^swap/?$",    SwapView.as_view()),
    re_path(r"^eaten/?$",   EatenView.as_view()),
]