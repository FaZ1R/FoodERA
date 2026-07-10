from django.urls import re_path
from .views import PopupView, RatingView, SurveyView, RewardView, AdminEvalListView

urlpatterns = [
    re_path(r"^popup/?$",   PopupView.as_view()),
    re_path(r"^rating/?$",  RatingView.as_view()),
    re_path(r"^survey/?$",  SurveyView.as_view()),
    re_path(r"^reward/?$",  RewardView.as_view()),
    re_path(r"^admin/?$",   AdminEvalListView.as_view()),
]