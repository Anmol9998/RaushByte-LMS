from django.utils import timezone

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from django.db import transaction
from enrollments.models import Enrollment
from progress.models import AssignmentCompletion
from progress.services import get_or_create_progress, recalculate_progress

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
)

from assignments.models import Assignment
from mentors.models import MentorCourseAssignment
from submissions.models import Submission

from .serializers import (
    MentorAssignmentSerializer,
    AssignmentSubmissionSerializer,
    GradeSubmissionSerializer,
    SubmissionFeedbackSerializer,
    AssignmentActionResponseSerializer,
    AssignmentStatisticsSerializer,
)
from .permissions import IsMentor

ASSIGNMENT_ID_PARAM = OpenApiParameter(
    name="assignment_id",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.PATH,
    description="Unique assignment ID.",
)

SUBMISSION_ID_PARAM = OpenApiParameter(
    name="submission_id",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.PATH,
    description="Unique submission ID.",
)


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"


def _has_course_access(mentor, course):
    return MentorCourseAssignment.objects.filter(
        mentor=mentor,
        course=course,
        is_active=True,
    ).exists()


def _get_mentor_assignment(mentor, assignment_id):
    try:
        assignment = Assignment.objects.get(
            id=assignment_id,
            created_by=mentor,
            is_deleted=False,
        )
    except Assignment.DoesNotExist:
        return None

    if not _has_course_access(mentor, assignment.course):
        return None

    return assignment


def _not_found():
    return Response(
        {"detail": "Assignment not found or access denied."},
        status=status.HTTP_404_NOT_FOUND,
    )


def _submission_not_found():
    return Response(
        {"detail": "Submission not found."},
        status=status.HTTP_404_NOT_FOUND,
    )


# ---------------------------------------------------------
# Assignment list and creation
# ---------------------------------------------------------


@extend_schema_view(
    get=extend_schema(
        summary="List mentor assignments",
        tags=["Mentor Assignments"],
    ),
    post=extend_schema(
        summary="Create assignment",
        request=MentorAssignmentSerializer,
        tags=["Mentor Assignments"],
    ),
)
class AssignmentListCreateView(APIView):
    permission_classes = [IsMentor]
    serializer_class = MentorAssignmentSerializer

    def get(self, request):
        assignments = (
            Assignment.objects.filter(
                created_by=request.user,
                is_deleted=False,
                course__mentor_assignments__mentor=request.user,
                course__mentor_assignments__is_active=True,
            )
            .distinct()
            .order_by("-created_at")
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(assignments, request)

        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        course = serializer.validated_data["course"]

        if not _has_course_access(request.user, course):
            return Response(
                {"detail": "You are not assigned to this course."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assignment = serializer.save(created_by=request.user)

        return Response(
            self.serializer_class(assignment).data,
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------
# Assignment detail, update and delete
# ---------------------------------------------------------


class AssignmentDetailView(APIView):
    permission_classes = [IsMentor]
    serializer_class = MentorAssignmentSerializer

    def get(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        return Response(self.serializer_class(assignment).data)

    def patch(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        if assignment.status in ("closed", "archived"):
            return Response(
                {"detail": "This assignment cannot be modified."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = self.serializer_class(
            assignment,
            data=request.data,
            partial=True,
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        course = serializer.validated_data.get("course", assignment.course)

        if not _has_course_access(request.user, course):
            return Response(
                {"detail": "You are not assigned to this course."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer.save()

        return Response(self.serializer_class(assignment).data)

    def delete(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        if assignment.student_submissions.exists():
            assignment.status = "archived"
            assignment.save(update_fields=["status", "updated_at"])

            return Response(
                {"detail": "Assignment archived because submissions exist."},
                status=status.HTTP_200_OK,
            )

        assignment.soft_delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------
# Publish assignment
# ---------------------------------------------------------


class AssignmentPublishView(APIView):
    permission_classes = [IsMentor]

    @extend_schema(
        summary="Publish assignment",
        parameters=[ASSIGNMENT_ID_PARAM],
        request=None,
        tags=["Mentor Assignments"],
    )
    def post(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        if assignment.status == "published":
            return Response(
                {"detail": "Assignment is already published."},
                status=status.HTTP_409_CONFLICT,
            )

        if assignment.status in ("closed", "archived"):
            return Response(
                {"detail": "Closed or archived assignments cannot be published."},
                status=status.HTTP_409_CONFLICT,
            )

        assignment.status = "published"
        assignment.save(update_fields=["status", "updated_at"])

        return Response({"detail": "Assignment published."})


# ---------------------------------------------------------
# Close assignment
# ---------------------------------------------------------


class AssignmentCloseView(APIView):
    permission_classes = [IsMentor]

    @extend_schema(
        summary="Close assignment submissions",
        parameters=[ASSIGNMENT_ID_PARAM],
        request=None,
        tags=["Mentor Assignments"],
    )
    def post(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        if assignment.status == "closed":
            return Response(
                {"detail": "Assignment is already closed."},
                status=status.HTTP_409_CONFLICT,
            )

        assignment.status = "closed"
        assignment.save(update_fields=["status", "updated_at"])

        return Response({"detail": "Submissions closed."})


# ---------------------------------------------------------
# List submissions for an assignment
# ---------------------------------------------------------


class AssignmentSubmissionsView(APIView):
    permission_classes = [IsMentor]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        submissions = (
            Submission.objects.filter(
                assignment=assignment,
                is_active=True,
            )
            .select_related("student", "reviewed_by")
            .order_by("-submitted_at")
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(submissions, request)

        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)


# ---------------------------------------------------------
# Submission detail
# ---------------------------------------------------------


class AssignmentSubmissionDetailView(APIView):
    permission_classes = [IsMentor]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id, submission_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        try:
            submission = Submission.objects.select_related(
                "student", "reviewed_by"
            ).get(
                id=submission_id,
                assignment=assignment,
                is_active=True,
            )
        except Submission.DoesNotExist:
            return _submission_not_found()

        return Response(self.serializer_class(submission).data)


# ---------------------------------------------------------
# Grade submission
# ---------------------------------------------------------


class GradeSubmissionView(APIView):
    permission_classes = [IsMentor]
    serializer_class = GradeSubmissionSerializer

    @transaction.atomic
    def post(self, request, assignment_id, submission_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        try:
            submission = Submission.objects.get(
                id=submission_id,
                assignment=assignment,
                is_active=True,
            )
        except Submission.DoesNotExist:
            return _submission_not_found()

        if submission.status == "resubmission_requested":
            return Response(
                {"detail": "The student must submit the requested corrections first."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        marks = serializer.validated_data["marks_obtained"]

        if marks > assignment.total_marks:
            return Response(
                {"detail": "Marks cannot exceed total marks."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            enrollment = Enrollment.objects.get(
                student=submission.student,
                course=assignment.course,
                is_active=True,
            )
        except Enrollment.DoesNotExist:
            return Response(
                {"detail": "Student enrollment for this course was not found."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission.marks_obtained = marks
        submission.feedback = serializer.validated_data.get("feedback", "")
        submission.status = "graded"
        submission.is_graded = True
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save()

        passed = marks >= assignment.passing_marks

        completion, created = AssignmentCompletion.objects.get_or_create(
            enrollment=enrollment,
            assignment=assignment,
            defaults={"is_active": passed},
        )

        if not created and completion.is_active != passed:
            completion.is_active = passed
            completion.save(update_fields=["is_active"])

        progress = get_or_create_progress(enrollment)
        recalculate_progress(progress)

        return Response(
            {
                "message": "Submission graded successfully.",
                "passed": passed,
                "passing_marks": assignment.passing_marks,
                "progress": str(progress.progress_percentage),
                "submission": AssignmentSubmissionSerializer(submission).data,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# Submission feedback
# ---------------------------------------------------------


class SubmissionFeedbackView(APIView):
    permission_classes = [IsMentor]

    def post(self, request, assignment_id, submission_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        try:
            submission = Submission.objects.get(
                id=submission_id,
                assignment=assignment,
                is_active=True,
            )
        except Submission.DoesNotExist:
            return _submission_not_found()

        serializer = SubmissionFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        submission.feedback = serializer.validated_data.get("feedback", "")
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save(
            update_fields=[
                "feedback",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )

        return Response({"detail": "Feedback saved."})


# ---------------------------------------------------------
# Request resubmission
# ---------------------------------------------------------


class RequestResubmissionView(APIView):
    permission_classes = [IsMentor]

    def post(self, request, assignment_id, submission_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        try:
            submission = Submission.objects.get(
                id=submission_id,
                assignment=assignment,
                is_active=True,
            )
        except Submission.DoesNotExist:
            return _submission_not_found()

        if assignment.status == "closed":
            return Response(
                {"detail": "Assignment is closed."},
                status=status.HTTP_409_CONFLICT,
            )

        if not assignment.allow_resubmission:
            return Response(
                {"detail": "Resubmission is not allowed."},
                status=status.HTTP_409_CONFLICT,
            )

        submission.status = "resubmission_requested"
        submission.is_graded = False
        submission.marks_obtained = None
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()

        submission.save()

        return Response({"detail": "Corrections requested from student."})


# ---------------------------------------------------------
# Assignment statistics
# ---------------------------------------------------------


class AssignmentStatisticsView(APIView):
    permission_classes = [IsMentor]

    @extend_schema(
        summary="View assignment submission statistics",
        parameters=[ASSIGNMENT_ID_PARAM],
        responses={200: AssignmentStatisticsSerializer},
        tags=["Mentor Assignments"],
    )
    def get(self, request, assignment_id):
        assignment = _get_mentor_assignment(request.user, assignment_id)

        if not assignment:
            return _not_found()

        submissions = Submission.objects.filter(
            assignment=assignment,
            is_active=True,
        )

        total = submissions.count()
        graded = submissions.filter(is_graded=True).count()

        return Response(
            {
                "assignment_id": str(assignment.id),
                "total_submissions": total,
                "graded": graded,
                "pending": total - graded,
            }
        )


# ---------------------------------------------------------
# Pending evaluations
# ---------------------------------------------------------


class PendingEvaluationView(APIView):
    permission_classes = [IsMentor]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request):
        submissions = (
            Submission.objects.filter(
                assignment__created_by=request.user,
                assignment__is_deleted=False,
                assignment__course__mentor_assignments__mentor=request.user,
                assignment__course__mentor_assignments__is_active=True,
                is_active=True,
                status="submitted",
            )
            .select_related("assignment", "student", "reviewed_by")
            .distinct()
            .order_by("-submitted_at")
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(submissions, request)

        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)
