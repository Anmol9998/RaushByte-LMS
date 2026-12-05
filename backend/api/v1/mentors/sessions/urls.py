from django.urls import re_path
from .views import (
    MentorSessionListCreateView,
    MentorSessionDetailView,
    SessionActionView,
    SessionAttendeesView,
    SessionAttendanceView,
    SessionRecordingView,
)

urlpatterns = [
    re_path(r"^$", MentorSessionListCreateView.as_view(), name="mentor-session-list-create"),
    re_path(r"^(?P<session_id>[^/.]+)/$", MentorSessionDetailView.as_view(), name="mentor-session-detail"),
    re_path(r"^(?P<session_id>[^/.]+)/(?P<action>start|end|cancel|reschedule)/?$", SessionActionView.as_view(), name="mentor-session-action"),
    re_path(r"^(?P<session_id>[^/.]+)/attendees/?$", SessionAttendeesView.as_view(), name="mentor-session-attendees"),
    re_path(r"^(?P<session_id>[^/.]+)/attendance/?$", SessionAttendanceView.as_view(), name="mentor-session-attendance"),
    re_path(r"^(?P<session_id>[^/.]+)/recording/?$", SessionRecordingView.as_view(), name="mentor-session-recording"),
]
