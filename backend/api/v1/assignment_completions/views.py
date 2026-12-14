
from django.db import transaction

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes

from .permissions import IsAuthenticatedUser
from .serializers import (
    AssignmentCompletionCreateSerializer,
    AssignmentCompletionSerializer,
)

from assignments.models import Assignment
from enrollments.models import Enrollment
from progress.models import AssignmentCompletion
from progress.services import (
    get_or_create_progress,
    increment_progress,
)


class AssignmentCompletionView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(
        request=AssignmentCompletionCreateSerializer,
        responses={
            201: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        },
        description="Mark an assignment as completed and update student progress.",
    )
    @transaction.atomic
    def post(self, request):
        # Validate request data
        serializer = AssignmentCompletionCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        enrollment = serializer.validated_data["enrollment"]
        assignment = serializer.validated_data["assignment"]

        # Fetch related objects
        enrollment = Enrollment.objects.select_related(
            "student",
            "course",
        ).get(pk=enrollment.pk)

        assignment = Assignment.objects.select_related(
            "module",
            "module__course",
        ).get(pk=assignment.pk)

        # Verify assignment belongs to enrolled course
        if str(assignment.module.course.id) != str(enrollment.course.id):
            return Response(
                {
                    "detail": "Assignment does not belong to this course."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Create assignment completion
        completion, created = AssignmentCompletion.objects.get_or_create(
            enrollment=enrollment,
            assignment=assignment,
        )

        if not created:
            return Response(
                {
                    "detail": "Assignment already completed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update progress
        progress = get_or_create_progress(enrollment)

        increment_progress(
            progress,
            "completed_assignments",
        )

        return Response(
            {
                "message": "Assignment completed successfully.",
                "progress": str(progress.progress_percentage),
            },
            status=status.HTTP_201_CREATED,
        )
