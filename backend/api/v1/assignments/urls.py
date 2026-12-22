from django.urls import path

from .views import AssignmentListView, AssignmentDetailView

urlpatterns = [
    path("", AssignmentListView.as_view(), name="assignment-list"),
    path("<str:pk>/", AssignmentDetailView.as_view(), name="assignment-detail"),
]
