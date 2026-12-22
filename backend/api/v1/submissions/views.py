from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import (
    MultiPartParser,
    FormParser,
    JSONParser,
)

from submissions.models import Submission
from mentors.models import MentorCourseAssignment

from .serializers import SubmissionSerializer


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class SubmissionAccessMixin:
    def get_queryset(self):
        user = self.request.user

        queryset = (
            Submission.objects.filter(is_active=True)
            .select_related(
                "assignment",
                "student",
                "reviewed_by",
            )
            .order_by("-submitted_at")
        )

        if is_admin(user):
            return queryset

        role = getattr(user, "role", "")

        if role == "student":
            return queryset.filter(student=user)

        if role == "mentor":
            course_ids = MentorCourseAssignment.objects.filter(
                mentor=user,
                is_active=True,
            ).values_list("course_id", flat=True)

            return queryset.filter(assignment__course_id__in=course_ids)

        return queryset.none()


class SubmissionListCreateView(
    SubmissionAccessMixin,
    generics.ListCreateAPIView,
):
    serializer_class = SubmissionSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = super().get_queryset()

        assignment_id = self.request.query_params.get("assignment_id")
        student_id = self.request.query_params.get("student_id")

        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)

        # Students cannot use this parameter to view another student's work.
        if student_id and is_admin(self.request.user):
            queryset = queryset.filter(student_id=student_id)

        return queryset

    def create(self, request, *args, **kwargs):
        if getattr(request.user, "role", "") != "student":
            raise serializers.ValidationError("Only students can submit assignments.")

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        assignment = serializer.validated_data["assignment"]

        existing = Submission.objects.filter(
            assignment=assignment,
            student=request.user,
            is_active=True,
        ).first()

        if existing:
            if (
                existing.status != "resubmission_requested"
                or not assignment.allow_resubmission
            ):
                raise serializers.ValidationError(
                    "A submission already exists. You can submit again only when your mentor requests a resubmission."
                )

            serializer = self.get_serializer(
                existing,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)

            submission = serializer.save(
                status="submitted",
                marks_obtained=None,
                feedback="",
                is_graded=False,
                reviewed_by=None,
                reviewed_at=None,
            )

            response_status = status.HTTP_200_OK

        else:
            submission = serializer.save(student=request.user)
            response_status = status.HTTP_201_CREATED

        return Response(
            self.get_serializer(submission).data,
            status=response_status,
        )


class SubmissionDetailView(
    SubmissionAccessMixin,
    generics.RetrieveUpdateAPIView,
):
    serializer_class = SubmissionSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def update(self, request, *args, **kwargs):
        submission = self.get_object()

        if getattr(request.user, "role", "") != "student":
            raise serializers.ValidationError(
                "Only students can update their own submissions."
            )

        if submission.student_id != request.user.id:
            raise serializers.ValidationError(
                "You cannot update another student's submission."
            )

        if (
            submission.status != "resubmission_requested"
            or not submission.assignment.allow_resubmission
        ):
            raise serializers.ValidationError(
                "This submission is not currently open for resubmission."
            )

        partial = kwargs.pop("partial", False)

        serializer = self.get_serializer(
            submission,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)

        updated_submission = serializer.save(
            status="submitted",
            marks_obtained=None,
            feedback="",
            is_graded=False,
            reviewed_by=None,
            reviewed_at=None,
        )

        return self._response(updated_submission)

    def _response(self, submission):
        from rest_framework.response import Response

        return Response(self.get_serializer(submission).data)
