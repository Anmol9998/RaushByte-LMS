from django.urls import path
from .views import EnrollmentListCreateView
from .views import EnrollmentListCreateView, StudentAssignmentListView

urlpatterns = [
    path(
        "enrollments/",
        EnrollmentListCreateView.as_view(),
        name="student-enrollments",
    ),
    path(
        "assignments/",
        StudentAssignmentListView.as_view(),
        name="student-assignments",
    ),
]
