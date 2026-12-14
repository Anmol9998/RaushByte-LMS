
from django.utils import timezone

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
)
from drf_spectacular.types import OpenApiTypes

from assignments.models import Assignment, AssignmentSubmission

from .serializers import (
    MentorAssignmentSerializer,
    AssignmentSubmissionSerializer,
    GradeSubmissionSerializer,
    SubmissionFeedbackSerializer,
    AssignmentActionResponseSerializer,
    AssignmentStatisticsSerializer,
)

from .permissions import IsMentor, IsAssignmentOwner


# ---------------------------------------------------------------------
# Reusable API documentation parameters
# ---------------------------------------------------------------------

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


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def _forbidden_response(
    detail="Forbidden: only mentors can access this endpoint."
):
    return Response(
        {"detail": detail},
        status=status.HTTP_403_FORBIDDEN,
    )


# ---------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------

class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"


# ---------------------------------------------------------------------
# Assignment List and Create
# ---------------------------------------------------------------------

@extend_schema_view(
    get=extend_schema(
        operation_id="list_mentor_assignments",
        summary="List mentor-created/managed assignments",
        responses={200: OpenApiTypes.OBJECT},
        tags=["Mentor Assignments"],
    ),
    post=extend_schema(
        operation_id="create_mentor_assignment",
        summary="Create assignment",
        request=MentorAssignmentSerializer,
        responses={
            201: MentorAssignmentSerializer,
            400: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Assignments"],
    ),
)
class AssignmentListCreateView(APIView):
    permission_classes = [IsMentor]
    serializer_class = MentorAssignmentSerializer

    def get(self, request):
        assignments = Assignment.objects.filter(
            created_by=request.user,
            is_deleted=False,
        ).order_by("-created_at")

        paginator = StandardPagination()

        page = paginator.paginate_queryset(
            assignments,
            request,
        )

        serializer = MentorAssignmentSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = MentorAssignmentSerializer(
            data=request.data,
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        assignment = serializer.save(
            created_by=request.user,
        )

        return Response(
            MentorAssignmentSerializer(assignment).data,
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------------------
# Assignment Detail, Update and Delete
# ---------------------------------------------------------------------

@extend_schema_view(
    get=extend_schema(
        operation_id="view_mentor_assignment",
        summary="View assignment",
        parameters=[ASSIGNMENT_ID_PARAM],
        responses={
            200: MentorAssignmentSerializer,
            404: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Assignments"],
    ),
    patch=extend_schema(
        operation_id="update_mentor_assignment",
        summary="Update assignment",
        request=MentorAssignmentSerializer,
        parameters=[ASSIGNMENT_ID_PARAM],
        responses={
            200: MentorAssignmentSerializer,
            400: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
            409: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Assignments"],
    ),
    delete=extend_schema(
        operation_id="archive_mentor_assignment",
        summary="Archive assignment",
        parameters=[ASSIGNMENT_ID_PARAM],
        responses={
            200: AssignmentActionResponseSerializer,
            204: None,
            404: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Assignments"],
    ),
)
class AssignmentDetailView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    lookup_url_kwarg = "assignment_id"
    serializer_class = MentorAssignmentSerializer

    def get_object(self, assignment_id: str):
        try:
            return Assignment.objects.get(
                id=assignment_id,
                is_deleted=False,
            )
        except Assignment.DoesNotExist:
            return None

    def get(self, request, assignment_id):
        assignment = self.get_object(assignment_id)

        if not assignment:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            MentorAssignmentSerializer(assignment).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request, assignment_id):
        assignment = self.get_object(assignment_id)

        if not assignment:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if assignment.status in ("closed", "archived"):
            return Response(
                {
                    "detail": (
                        "Cannot modify a %s assignment."
                        % assignment.status
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        serializer = MentorAssignmentSerializer(
            assignment,
            data=request.data,
            partial=True,
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()

        return Response(
            MentorAssignmentSerializer(assignment).data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request, assignment_id):
        assignment = self.get_object(assignment_id)

        if not assignment:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if assignment.submissions.exists():
            assignment.status = "archived"

            assignment.save(
                update_fields=["status", "updated_at"],
            )

            return Response(
                {"detail": "Assignment archived."},
                status=status.HTTP_200_OK,
            )

        assignment.soft_delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )


# ---------------------------------------------------------------------
# Publish Assignment
# ---------------------------------------------------------------------

@extend_schema(
    summary="Publish assignment",
    request=None,
    parameters=[ASSIGNMENT_ID_PARAM],
    responses={
        200: AssignmentActionResponseSerializer,
        404: OpenApiTypes.OBJECT,
        409: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class AssignmentPublishView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                created_by=request.user,
                is_deleted=False,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if assignment.status == "published":
            return Response(
                {"detail": "Assignment already published."},
                status=status.HTTP_409_CONFLICT,
            )

        assignment.status = "published"

        assignment.save(
            update_fields=["status", "updated_at"],
        )

        return Response(
            {"detail": "Assignment published."},
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Close Assignment
# ---------------------------------------------------------------------

@extend_schema(
    summary="Close submissions",
    request=None,
    parameters=[ASSIGNMENT_ID_PARAM],
    responses={
        200: AssignmentActionResponseSerializer,
        404: OpenApiTypes.OBJECT,
        409: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class AssignmentCloseView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                created_by=request.user,
                is_deleted=False,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if assignment.status == "closed":
            return Response(
                {"detail": "Assignment already closed."},
                status=status.HTTP_409_CONFLICT,
            )

        assignment.status = "closed"

        assignment.save(
            update_fields=["status", "updated_at"],
        )

        return Response(
            {"detail": "Submissions closed."},
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Assignment Submissions
# ---------------------------------------------------------------------

@extend_schema_view(
    get=extend_schema(
        operation_id="mentor_assignment_submission_list",
        summary="List assignment submissions",
        parameters=[ASSIGNMENT_ID_PARAM],
        responses={
            200: OpenApiTypes.OBJECT,
        },
        tags=["Mentor Assignments"],
    )
)
class AssignmentSubmissionsView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                created_by=request.user,
                is_deleted=False,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        submissions = assignment.submissions.filter(
            is_deleted=False,
        ).order_by("-submitted_at")

        paginator = StandardPagination()

        page = paginator.paginate_queryset(
            submissions,
            request,
        )

        serializer = AssignmentSubmissionSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)


# ---------------------------------------------------------------------
# Assignment Submission Detail
# ---------------------------------------------------------------------

@extend_schema_view(
    get=extend_schema(
        operation_id="mentor_assignment_submission_retrieve",
        summary="Retrieve assignment submission",
        parameters=[
            ASSIGNMENT_ID_PARAM,
            SUBMISSION_ID_PARAM,
        ],
        responses={
            200: AssignmentSubmissionSerializer,
        },
        tags=["Mentor Assignments"],
    )
)
class AssignmentSubmissionDetailView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(
                id=submission_id,
                assignment_id=assignment_id,
                is_deleted=False,
            )
        except AssignmentSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()

        return Response(
            AssignmentSubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Grade Submission
# ---------------------------------------------------------------------

@extend_schema(
    summary="Evaluate submission",
    request=GradeSubmissionSerializer,
    parameters=[
        ASSIGNMENT_ID_PARAM,
        SUBMISSION_ID_PARAM,
    ],
    responses={
        200: AssignmentSubmissionSerializer,
        400: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT,
        409: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class GradeSubmissionView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = GradeSubmissionSerializer

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(
                id=submission_id,
                assignment_id=assignment_id,
                is_deleted=False,
            )
        except AssignmentSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()

        if submission.status == "finalized":
            return Response(
                {"detail": "Submission already finalized."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = GradeSubmissionSerializer(
            data=request.data,
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        marks = serializer.validated_data["marks_obtained"]

        if marks > submission.assignment.total_marks:
            return Response(
                {"detail": "Marks obtained exceed total marks."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission.marks_obtained = marks
        submission.feedback = serializer.validated_data.get(
            "feedback",
            "",
        )
        submission.status = serializer.validated_data.get(
            "status",
            "graded",
        )
        submission.graded_by = request.user
        submission.graded_at = timezone.now()

        submission.save()

        return Response(
            AssignmentSubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Submission Feedback
# ---------------------------------------------------------------------

@extend_schema(
    summary="Provide feedback",
    request=SubmissionFeedbackSerializer,
    parameters=[
        ASSIGNMENT_ID_PARAM,
        SUBMISSION_ID_PARAM,
    ],
    responses={
        200: AssignmentActionResponseSerializer,
        400: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class SubmissionFeedbackView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(
                id=submission_id,
                assignment_id=assignment_id,
                is_deleted=False,
            )
        except AssignmentSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()

        serializer = SubmissionFeedbackSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        feedback = serializer.validated_data["feedback"]

        submission.feedback = feedback

        submission.save(
            update_fields=["feedback", "updated_at"],
        )

        return Response(
            {"detail": "Feedback provided."},
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Request Resubmission
# ---------------------------------------------------------------------

@extend_schema(
    summary="Request correction",
    request=None,
    parameters=[
        ASSIGNMENT_ID_PARAM,
        SUBMISSION_ID_PARAM,
    ],
    responses={
        200: AssignmentActionResponseSerializer,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT,
        409: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class RequestResubmissionView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(
                id=submission_id,
                assignment_id=assignment_id,
                is_deleted=False,
            )
        except AssignmentSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()

        if submission.assignment.status == "closed":
            return Response(
                {"detail": "Assignment has been closed."},
                status=status.HTTP_409_CONFLICT,
            )

        if not submission.assignment.allow_resubmission:
            return Response(
                {
                    "detail": (
                        "Resubmission not allowed for this assignment."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        submission.status = "resubmission_requested"

        submission.save(
            update_fields=["status", "updated_at"],
        )

        return Response(
            {"detail": "Resubmission requested."},
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Assignment Statistics
# ---------------------------------------------------------------------

@extend_schema(
    summary="View submission statistics",
    parameters=[ASSIGNMENT_ID_PARAM],
    responses={
        200: AssignmentStatisticsSerializer,
        404: OpenApiTypes.OBJECT,
    },
    tags=["Mentor Assignments"],
)
class AssignmentStatisticsView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def get(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                created_by=request.user,
                is_deleted=False,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"detail": "Assignment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        submissions = assignment.submissions.filter(
            is_deleted=False,
        )

        total = submissions.count()
        graded = submissions.filter(status="graded").count()

        return Response(
            {
                "assignment_id": str(assignment.id),
                "total_submissions": total,
                "graded": graded,
                "pending": total - graded,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------
# Pending Evaluations
# ---------------------------------------------------------------------

@extend_schema(
    summary="View submissions awaiting grading",
    responses={200: OpenApiTypes.OBJECT},
    tags=["Mentor Assignments"],
)
class PendingEvaluationView(APIView):
    permission_classes = [IsMentor]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request):
        submissions = AssignmentSubmission.objects.filter(
            assignment__created_by=request.user,
            assignment__is_deleted=False,
            is_deleted=False,
            status="submitted",
        ).order_by("-submitted_at")

        paginator = StandardPagination()

        page = paginator.paginate_queryset(
            submissions,
            request,
        )

        serializer = AssignmentSubmissionSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)
