from django.urls import re_path
from .views import (
    AssignmentListCreateView,
    AssignmentDetailView,
    AssignmentPublishView,
    AssignmentCloseView,
    AssignmentSubmissionsView,
    AssignmentSubmissionDetailView,
    GradeSubmissionView,
    SubmissionFeedbackView,
    RequestResubmissionView,
    AssignmentStatisticsView,
    PendingEvaluationView,
)

urlpatterns = [
    re_path(r"^$", AssignmentListCreateView.as_view(), name="mentor-assignment-list-create"),
    re_path(r"^(?P<assignment_id>[^/.]+)/$", AssignmentDetailView.as_view(), name="mentor-assignment-detail"),
    re_path(r"^(?P<assignment_id>[^/.]+)/publish/?$", AssignmentPublishView.as_view(), name="mentor-assignment-publish"),
    re_path(r"^(?P<assignment_id>[^/.]+)/close/?$", AssignmentCloseView.as_view(), name="mentor-assignment-close"),
    re_path(r"^(?P<assignment_id>[^/.]+)/submissions/?$", AssignmentSubmissionsView.as_view(), name="mentor-assignment-submissions"),
    re_path(r"^(?P<assignment_id>[^/.]+)/submissions/(?P<submission_id>[^/.]+)/$", AssignmentSubmissionDetailView.as_view(), name="mentor-assignment-submission-detail"),
    re_path(r"^(?P<assignment_id>[^/.]+)/submissions/(?P<submission_id>[^/.]+)/grade/?$", GradeSubmissionView.as_view(), name="mentor-grade-submission"),
    re_path(r"^(?P<assignment_id>[^/.]+)/submissions/(?P<submission_id>[^/.]+)/feedback/?$", SubmissionFeedbackView.as_view(), name="mentor-submission-feedback"),
    re_path(r"^(?P<assignment_id>[^/.]+)/submissions/(?P<submission_id>[^/.]+)/request-resubmission/?$", RequestResubmissionView.as_view(), name="mentor-request-resubmission"),
    re_path(r"^(?P<assignment_id>[^/.]+)/statistics/?$", AssignmentStatisticsView.as_view(), name="mentor-assignment-statistics"),
    re_path(r"^pending-evaluation/?$", PendingEvaluationView.as_view(), name="mentor-pending-evaluation"),
]
