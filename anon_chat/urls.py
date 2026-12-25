from django.urls import path

from . import views

urlpatterns = [
    path("join/", views.JoinView.as_view()),
    path("status/", views.StatusView.as_view()),
    path("cancel/", views.CancelView.as_view()),
    path("rooms/<int:pk>/", views.RoomView.as_view()),
    path("rooms/<int:pk>/messages/", views.MessageView.as_view()),
    path("rooms/<int:pk>/reveal/", views.RevealView.as_view()),
    path("rooms/<int:pk>/leave/", views.LeaveView.as_view()),
]
