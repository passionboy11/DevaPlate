# plate/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("detect/", views.detect_plate, name="detect_plate"),
    path("history/", views.history, name="history"),
]
