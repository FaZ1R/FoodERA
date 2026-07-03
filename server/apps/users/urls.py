from django.urls import re_path
from .views import RegisterView, LoginView, ProfileView

urlpatterns = [
    re_path(r"^register/?$", RegisterView.as_view()),
    re_path(r"^login/?$",    LoginView.as_view()),
    re_path(r"^profile/?$",  ProfileView.as_view()),
]