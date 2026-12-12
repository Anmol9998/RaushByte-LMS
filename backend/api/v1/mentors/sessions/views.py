from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from mentors.models import MentorSession
from .serializers import MentorSessionSerializer, SessionCreateSerializer
from .permissions import IsMentor, IsSessionOwner


def _forbidden_response(detail="Forbidden: only mentors can access this endpoint."):
    return Response({"detail": detail}, status=status.HTTP_403_FORBIDDEN)

@extend_schema_view(
    get=extend_schema(summary="List all mentor sessions", tags=["Mentor Sessions"]),
    post=extend_schema(summary="Schedule a live session", request=SessionCreateSerializer, tags=["Mentor Sessions"]),
)
class MentorSessionListCreateView(APIView):
    permission_classes = [IsMentor]
    serializer_class = MentorSessionSerializer

    def get(self, request):
        sessions = MentorSession.objects.filter(mentor=request.user, is_deleted=False).order_by("-scheduled_at")
        from rest_framework.pagination import PageNumberPagination
        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(sessions, request)
        serializer = MentorSessionSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = SessionCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        session = serializer.save(mentor=request.user)
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_201_CREATED)

class MentorSessionDetailView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    lookup_url_kwarg = "session_id"
    serializer_class = MentorSessionSerializer

    def get_object(self, request, session_id):
        try:
            return MentorSession.objects.get(id=session_id, is_deleted=False)
        except MentorSession.DoesNotExist:
            return None

    @extend_schema(summary="View session details", tags=["Mentor Sessions"])
    def get(self, request, session_id):
        session = self.get_object(request, session_id)
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Update session", tags=["Mentor Sessions"])
    def patch(self, request, session_id):
        session = self.get_object(request, session_id)
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        if session.status in ("LIVE", "COMPLETED", "CANCELLED"):
            return Response({"detail": "Cannot modify a session in %s state." % session.status}, status=status.HTTP_409_CONFLICT)
        serializer = SessionCreateSerializer(session, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Cancel/delete session", tags=["Mentor Sessions"])
    def delete(self, request, session_id):
        session = self.get_object(request, session_id)
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        if session.status == "LIVE":
            return Response({"detail": "Cannot cancel a live session."}, status=status.HTTP_409_CONFLICT)
        session.soft_delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class SessionActionView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    serializer_class = MentorSessionSerializer

    def get_session(self, request, session_id):
        try:
            return MentorSession.objects.get(id=session_id, is_deleted=False)
        except MentorSession.DoesNotExist:
            return None

    @extend_schema(summary="Start session", tags=["Mentor Sessions"])
    def post_start(self, request, session, now):
        if session.status != "SCHEDULED":
            return Response({"detail": "Only scheduled sessions can be started."}, status=status.HTTP_409_CONFLICT)
        session.status = "LIVE"
        session.started_at = now
        session.save(update_fields=["status", "started_at", "updated_at"])
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    @extend_schema(summary="End session", tags=["Mentor Sessions"])
    def post_end(self, request, session, now):
        if session.status != "LIVE":
            return Response({"detail": "Only live sessions can be ended."}, status=status.HTTP_409_CONFLICT)
        session.status = "COMPLETED"
        session.ended_at = now
        session.save(update_fields=["status", "ended_at", "updated_at"])
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Cancel session", tags=["Mentor Sessions"])
    def post_cancel(self, request, session, now):
        if session.status in ("COMPLETED", "CANCELLED"):
            return Response({"detail": "Session already %s." % session.status.lower()}, status=status.HTTP_409_CONFLICT)
        session.status = "CANCELLED"
        session.ended_at = now
        session.save(update_fields=["status", "ended_at", "updated_at"])
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Reschedule session", tags=["Mentor Sessions"])
    def post_reschedule(self, request, session, now):
        if session.status not in ("SCHEDULED", "RESCHEDULED"):
            return Response({"detail": "Cannot reschedule this session."}, status=status.HTTP_409_CONFLICT)
        new_time = request.data.get("scheduled_at")
        if not new_time:
            return Response({"detail": "scheduled_at is required."}, status=status.HTTP_400_BAD_REQUEST)
        session.scheduled_at = new_time
        session.status = "RESCHEDULED"
        session.save(update_fields=["scheduled_at", "status", "updated_at"])
        return Response(MentorSessionSerializer(session).data, status=status.HTTP_200_OK)

    def post(self, request, session_id, action=None):
        session = self.get_session(request, session_id)
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        now = timezone.now()
        handlers = {
            "start": self.post_start,
            "end": self.post_end,
            "cancel": self.post_cancel,
            "reschedule": self.post_reschedule,
        }
        handler = handlers.get(action)
        if not handler:
            return Response({"detail": "Invalid action."}, status=status.HTTP_400_BAD_REQUEST)
        return handler(request, session, now)

class SessionAttendeesView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]

    @extend_schema(summary="List session attendees", tags=["Mentor Sessions"])
    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(id=session_id, is_deleted=False)
        except MentorSession.DoesNotExist:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"session_id": session_id, "attendees": [], "count": 0}, status=status.HTTP_200_OK)

class SessionAttendanceView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]

    @extend_schema(summary="View session attendance", tags=["Mentor Sessions"])
    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(id=session_id, is_deleted=False)
        except MentorSession.DoesNotExist:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"session_id": session_id, "attendance": [], "count": 0}, status=status.HTTP_200_OK)

class SessionRecordingView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]

    @extend_schema(summary="Retrieve recording information", tags=["Mentor Sessions"])
    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(id=session_id, is_deleted=False)
        except MentorSession.DoesNotExist:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        if not session.recording_url:
            return Response({"detail": "Recording not available."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"session_id": session_id, "recording_url": session.recording_url}, status=status.HTTP_200_OK)
