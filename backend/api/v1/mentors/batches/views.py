from rest_framework import generics

from mentors.models import BatchStudent, BatchAnnouncement

from .serializers import BatchStudentSerializer, BatchAnnouncementSerializer


class BatchListCreateView(generics.ListCreateAPIView):
    """List all batches or create a new batch."""

    queryset = BatchAnnouncement.objects.none()  # Placeholder
    serializer_class = BatchAnnouncementSerializer


class BatchDetailView(generics.RetrieveAPIView):
    """Retrieve a specific batch."""

    queryset = BatchAnnouncement.objects.none()  # Placeholder
    serializer_class = BatchAnnouncementSerializer


class BatchStudentListView(generics.ListAPIView):
    """List students in a batch."""

    queryset = BatchStudent.objects.none()  # Placeholder
    serializer_class = BatchStudentSerializer


class BatchAnnouncementListCreateView(generics.ListCreateAPIView):
    """List all batch announcements or create a new announcement."""

    queryset = BatchAnnouncement.objects.none()  # Placeholder
    serializer_class = BatchAnnouncementSerializer