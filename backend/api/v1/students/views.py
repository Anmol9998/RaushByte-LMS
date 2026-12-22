from rest_framework import generics
from rest_framework.exceptions import ValidationError

from assignments.models import Assignment
from api.v1.assignments.serializers import AssignmentSerializer

from enrollments.models import Enrollment
from .serializers import EnrollmentSerializer
from api.v1.auth.permissions import IsStudentRole


class EnrollmentListCreateView(generics.ListCreateAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsStudentRole]

    def get_queryset(self):
        return Enrollment.objects.filter(student=self.request.user).select_related(
            "course"
        )

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]

        if not course.is_active:
            raise ValidationError(
                {"course": "This course is not available for enrollment."}
            )

        if Enrollment.objects.filter(
            student=self.request.user,
            course=course,
        ).exists():
            raise ValidationError(
                {"course": "You are already enrolled in this course."}
            )

        serializer.save(student=self.request.user)


class StudentAssignmentListView(generics.ListAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsStudentRole]

    def get_queryset(self):
        return (
            Assignment.objects.filter(
                course__enrollments__student=self.request.user,
                course__enrollments__is_active=True,
                course__enrollments__status__in=[
                    "enrolled",
                    "in_progress",
                    "completed",
                ],
                status="published",
                is_deleted=False,
            )
            .select_related("course", "module", "created_by")
            .distinct()
            .order_by("due_date", "-created_at")
        )
