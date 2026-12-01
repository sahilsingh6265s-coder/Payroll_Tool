from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from ledger import views
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("shift/<int:pk>/", views.detail, name="detail"),
    path("export/", views.export),
    path("login/", LoginView.as_view()),
    path("logout/", LogoutView.as_view()),
]
