
from django.utils import timezone

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
)

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from mentors.models import MentorSession

from .serializers import (
    MentorSessionSerializer,
    SessionCreateSerializer,
    SessionActionResponseSerializer,
    SessionAttendeesResponseSerializer,
    SessionAttendanceResponseSerializer,
    SessionRecordingResponseSerializer,
    SessionRescheduleSerializer,
)

from .permissions import IsMentor, IsSessionOwner


SESSION_ID_PARAM = OpenApiParameter(
    name="session_id",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.PATH,
    description="Unique mentor session ID.",
)

ACTION_PARAM = OpenApiParameter(
    name="action",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.PATH,
    description="Session action: start, end, cancel, or reschedule.",
)


def _forbidden_response(
    detail="Forbidden: only mentors can access this endpoint."
):
    return Response(
        {"detail": detail},
        status=status.HTTP_403_FORBIDDEN,
    )


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"


@extend_schema_view(
    get=extend_schema(
        summary="List all mentor sessions",
        description="Returns the authenticated mentor's sessions.",
        responses={200: MentorSessionSerializer(many=True)},
        tags=["Mentor Sessions"],
    ),
    post=extend_schema(
        operation_id="mentor_session_create",
        summary="Schedule a live session",
        request=SessionCreateSerializer,
        responses={
            201: MentorSessionSerializer,
            400: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Sessions"],
    ),
)
class MentorSessionListCreateView(APIView):
    permission_classes = [IsMentor]
    serializer_class = MentorSessionSerializer

    def get(self, request):
        sessions = MentorSession.objects.filter(
            mentor=request.user,
            is_deleted=False,
        ).order_by("-scheduled_at")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(sessions, request)

        serializer = MentorSessionSerializer(page, many=True)

        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = SessionCreateSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        session = serializer.save(mentor=request.user)

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema_view(
    get=extend_schema(
        summary="View session details",
        parameters=[SESSION_ID_PARAM],
        responses={
            200: MentorSessionSerializer,
            404: SessionActionResponseSerializer,
        },
        tags=["Mentor Sessions"],
    ),
    patch=extend_schema(
        summary="Update session",
        parameters=[SESSION_ID_PARAM],
        request=SessionCreateSerializer,
        responses={
            200: MentorSessionSerializer,
            400: OpenApiTypes.OBJECT,
            404: SessionActionResponseSerializer,
            409: SessionActionResponseSerializer,
        },
        tags=["Mentor Sessions"],
    ),
    delete=extend_schema(
        summary="Cancel/delete session",
        parameters=[SESSION_ID_PARAM],
        responses={
            204: None,
            404: SessionActionResponseSerializer,
            409: SessionActionResponseSerializer,
        },
        tags=["Mentor Sessions"],
    ),
)
class MentorSessionDetailView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    lookup_url_kwarg = "session_id"
    serializer_class = MentorSessionSerializer

    def get_object(self, request, session_id):
        try:
            session = MentorSession.objects.get(
                id=session_id,
                is_deleted=False,
            )
        except MentorSession.DoesNotExist:
            return None

        self.check_object_permissions(request, session)
        return session

    def get(self, request, session_id):
        session = self.get_object(request, session_id)

        if not session:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request, session_id):
        session = self.get_object(request, session_id)

        if not session:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if session.status in ("LIVE", "COMPLETED", "CANCELLED"):
            return Response(
                {
                    "detail": (
                        "Cannot modify a session in %s state."
                        % session.status
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        serializer = SessionCreateSerializer(
            session,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request, session_id):
        session = self.get_object(request, session_id)

        if not session:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if session.status == "LIVE":
            return Response(
                {"detail": "Cannot cancel a live session."},
                status=status.HTTP_409_CONFLICT,
            )

        session.soft_delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
    
class SessionActionView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    serializer_class = MentorSessionSerializer

    def get_session(self, request, session_id):
        try:
            session = MentorSession.objects.get(
                id=session_id,
                is_deleted=False,
            )
        except MentorSession.DoesNotExist:
            return None

        self.check_object_permissions(request, session)
        return session

    def post_start(self, request, session, now):
        if session.status != "SCHEDULED":
            return Response(
                {"detail": "Only scheduled sessions can be started."},
                status=status.HTTP_409_CONFLICT,
            )

        session.status = "LIVE"
        session.started_at = now
        session.save(
            update_fields=["status", "started_at", "updated_at"]
        )

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    def post_end(self, request, session, now):
        if session.status != "LIVE":
            return Response(
                {"detail": "Only live sessions can be ended."},
                status=status.HTTP_409_CONFLICT,
            )

        session.status = "COMPLETED"
        session.ended_at = now
        session.save(
            update_fields=["status", "ended_at", "updated_at"]
        )

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    def post_cancel(self, request, session, now):
        if session.status in ("COMPLETED", "CANCELLED"):
            return Response(
                {
                    "detail": (
                        "Session already %s."
                        % session.status.lower()
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        session.status = "CANCELLED"
        session.ended_at = now
        session.save(
            update_fields=["status", "ended_at", "updated_at"]
        )

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    def post_reschedule(self, request, session, now):
        if session.status not in ("SCHEDULED", "RESCHEDULED"):
            return Response(
                {"detail": "Cannot reschedule this session."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = SessionRescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session.scheduled_at = serializer.validated_data["scheduled_at"]
        session.status = "RESCHEDULED"

        session.save(
            update_fields=["scheduled_at", "status", "updated_at"]
        )

        return Response(
            MentorSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        operation_id="mentor_session_action",
        summary="Perform a session action",
        description=(
            "Supported actions: start, end, cancel, and reschedule."
        ),
        parameters=[SESSION_ID_PARAM, ACTION_PARAM],
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "scheduled_at": {
                        "type": "string",
                        "format": "date-time",
                    }
                },
            }
        },
        responses={
            200: MentorSessionSerializer,
            400: SessionActionResponseSerializer,
            404: SessionActionResponseSerializer,
            409: SessionActionResponseSerializer,
        },
        tags=["Mentor Sessions"],
    )
    def post(self, request, session_id, action=None):
        session = self.get_session(request, session_id)

        if not session:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        handlers = {
            "start": self.post_start,
            "end": self.post_end,
            "cancel": self.post_cancel,
            "reschedule": self.post_reschedule,
        }

        handler = handlers.get(action)

        if not handler:
            return Response(
                {"detail": "Invalid action."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return handler(request, session, timezone.now())


@extend_schema(
    summary="List session attendees",
    parameters=[SESSION_ID_PARAM],
    responses={
        200: SessionAttendeesResponseSerializer,
        404: SessionActionResponseSerializer,
    },
    tags=["Mentor Sessions"],
)
class SessionAttendeesView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    serializer_class = SessionAttendeesResponseSerializer

    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(
                id=session_id,
                is_deleted=False,
            )
        except MentorSession.DoesNotExist:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        self.check_object_permissions(request, session)

        data = {
            "session_id": str(session.id),
            "attendees": [],
            "count": 0,
        }

        return Response(data, status=status.HTTP_200_OK)


@extend_schema(
    summary="View session attendance",
    parameters=[SESSION_ID_PARAM],
    responses={
        200: SessionAttendanceResponseSerializer,
        404: SessionActionResponseSerializer,
    },
    tags=["Mentor Sessions"],
)
class SessionAttendanceView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    serializer_class = SessionAttendanceResponseSerializer

    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(
                id=session_id,
                is_deleted=False,
            )
        except MentorSession.DoesNotExist:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        self.check_object_permissions(request, session)

        data = {
            "session_id": str(session.id),
            "attendance": [],
            "count": 0,
        }

        return Response(data, status=status.HTTP_200_OK)


@extend_schema(
    summary="Retrieve recording information",
    parameters=[SESSION_ID_PARAM],
    responses={
        200: SessionRecordingResponseSerializer,
        404: SessionActionResponseSerializer,
    },
    tags=["Mentor Sessions"],
)
class SessionRecordingView(APIView):
    permission_classes = [IsMentor, IsSessionOwner]
    serializer_class = SessionRecordingResponseSerializer

    def get(self, request, session_id):
        try:
            session = MentorSession.objects.get(
                id=session_id,
                is_deleted=False,
            )
        except MentorSession.DoesNotExist:
            return Response(
                {"detail": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        self.check_object_permissions(request, session)

        if not session.recording_url:
            return Response(
                {"detail": "Recording not available."},
                status=status.HTTP_404_NOT_FOUND,
            )

        data = {
            "session_id": str(session.id),
            "recording_url": session.recording_url,
        }

        return Response(data, status=status.HTTP_200_OK)
