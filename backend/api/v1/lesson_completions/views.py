from django.db import transaction

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes

from .permissions import IsStudentRole
from .serializers import (
    LessonCompletionCreateSerializer,
    LessonCompletionSerializer,
)

from courses.models import Lesson
from enrollments.models import Enrollment
from progress.models import LessonCompletion
from progress.services import (
    get_or_create_progress,
    increment_progress,
)


class LessonCompletionView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    @extend_schema(
        responses={200: LessonCompletionSerializer(many=True)},
        description="Retrieve the authenticated student's lesson completions.",
    )
    def get(self, request):
        completions = LessonCompletion.objects.filter(
            enrollment__student=request.user,
            is_active=True,
        ).select_related(
            "enrollment",
            "enrollment__course",
            "lesson",
            "lesson__module",
        )

        enrollment_id = request.query_params.get("enrollment")

        if enrollment_id:
            completions = completions.filter(enrollment_id=enrollment_id)

        serializer = LessonCompletionSerializer(
            completions,
            many=True,
        )

        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=LessonCompletionCreateSerializer,
        responses={
            200: OpenApiTypes.OBJECT,
            201: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        },
        description="Mark a lesson as completed and update student progress.",
    )
    @transaction.atomic
    def post(self, request):
        serializer = LessonCompletionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        enrollment = serializer.validated_data["enrollment"]
        lesson = serializer.validated_data["lesson"]

        if enrollment.student_id != request.user.id:
            return Response(
                {"detail": "You cannot update another student's progress."},
                status=status.HTTP_403_FORBIDDEN,
            )

        enrollment = Enrollment.objects.select_related("student", "course").get(
            pk=enrollment.pk
        )

        lesson = Lesson.objects.select_related("module", "module__course").get(
            pk=lesson.pk
        )

        if str(lesson.module.course_id) != str(enrollment.course_id):
            return Response(
                {"detail": "Lesson does not belong to this course."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        completion, created = LessonCompletion.objects.get_or_create(
            enrollment=enrollment,
            lesson=lesson,
            defaults={"is_active": True},
        )

        if not created and not completion.is_active:
            completion.is_active = True
            completion.save(update_fields=["is_active"])

        progress = get_or_create_progress(enrollment)

        increment_progress(progress, "completed_lessons")

        return Response(
            {
                "message": (
                    "Lesson completed successfully."
                    if created
                    else "Lesson is already completed."
                ),
                "completion": LessonCompletionSerializer(completion).data,
                "progress": str(progress.progress_percentage),
            },
            status=(status.HTTP_201_CREATED if created else status.HTTP_200_OK),
        )
