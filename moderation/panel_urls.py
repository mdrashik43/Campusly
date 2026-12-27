from django.urls import path

from . import panel

urlpatterns = [
    path("stats/", panel.StatsView.as_view()),
    path("reports/", panel.ReportsView.as_view()),
    path("reports/<int:pk>/", panel.ReportActionView.as_view()),
    path("students/", panel.StudentsView.as_view()),
    path("students/<uuid:pk>/", panel.StudentActionView.as_view()),
]
