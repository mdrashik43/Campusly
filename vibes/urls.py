from django.urls import path

from . import views

urlpatterns = [path("quiz/", views.QuizView.as_view()), path("discover/", views.DiscoverView.as_view()),
    path("report/", views.ReportCardView.as_view())]
