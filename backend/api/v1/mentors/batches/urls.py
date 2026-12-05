from django.urls import re_path

from .views import BatchListCreateView, BatchDetailView, BatchStudentListView, BatchAnnouncementListCreateView

urlpatterns = [
    re_path(r"^$", BatchListCreateView.as_view(), name="batch-list-create"),
    re_path(
        r"^(?P<batch_id>[^/.]+)/$",
        BatchDetailView.as_view(),
        name="batch-detail",
    ),
    re_path(
        r"^(?P<batch_id>[^/.]+)/students/$",
        BatchStudentListView.as_view(),
        name="batch-students",
    ),
    re_path(
        r"^(?P<batch_id>[^/.]+)/announcements/$",
        BatchAnnouncementListCreateView.as_view(),
        name="batch-announcements",
    ),
]