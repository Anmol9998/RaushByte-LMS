
from django.db import transaction

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes

from .permissions import IsStudentRole
from .serializers import LessonCompletionCreateSerializer

from courses.models import Lesson
from enrollments.models import Enrollment
from progress.models import LessonCompletion
from progress.services import (
    get_or_create_progress,
    increment_progress,
)


class LessonCompletionView(APIView):
    permission_classes = [IsStudentRole]

    @extend_schema(
        request=LessonCompletionCreateSerializer,
        responses={
            201: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        },
        description="Mark a lesson as completed and update student progress.",
    )
    @transaction.atomic
    def post(self, request):

        # Validate request data
        serializer = LessonCompletionCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        enrollment = serializer.validated_data["enrollment"]
        lesson = serializer.validated_data["lesson"]

        # Verify enrollment belongs to authenticated student
        if enrollment.student_id != request.user.id:
            return Response(
                {
                    "detail": "You cannot update another student's progress."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Fetch related objects
        enrollment = Enrollment.objects.select_related(
            "student",
            "course",
        ).get(pk=enrollment.pk)

        lesson = Lesson.objects.select_related(
            "module",
            "module__course",
        ).get(pk=lesson.pk)

        # Verify lesson belongs to enrolled course
        if str(lesson.module.course.id) != str(enrollment.course.id):
            return Response(
                {
                    "detail": "Lesson does not belong to this course."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Prevent duplicate completion
        completion, created = LessonCompletion.objects.get_or_create(
            enrollment=enrollment,
            lesson=lesson,
        )

        if not created:
            return Response(
                {
                    "detail": "Lesson already completed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update student progress
        progress = get_or_create_progress(enrollment)

        increment_progress(
            progress,
            "completed_lessons",
        )

        return Response(
            {
                "message": "Lesson completed successfully.",
                "progress": str(progress.progress_percentage),
            },
            status=status.HTTP_201_CREATED,
        )
