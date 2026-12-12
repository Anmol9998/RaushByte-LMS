from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone

from assignments.models import Assignment, AssignmentSubmission
from .serializers import AssignmentSerializer, AssignmentSubmissionSerializer, GradeSubmissionSerializer
from .permissions import IsMentor, IsAssignmentOwner


def _forbidden_response(detail="Forbidden: only mentors can access this endpoint."):
    return Response({"detail": detail}, status=status.HTTP_403_FORBIDDEN)


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"

@extend_schema_view(
    get=extend_schema(summary="List mentor-created/managed assignments", tags=["Mentor Assignments"]),
    post=extend_schema(summary="Create assignment", request=AssignmentSerializer, tags=["Mentor Assignments"]),
)
class AssignmentListCreateView(APIView):
    permission_classes = [IsMentor]
    serializer_class = AssignmentSerializer

    def get(self, request):
        assignments = Assignment.objects.filter(created_by=request.user, is_deleted=False).order_by("-created_at")
        paginator = StandardPagination()
        page = paginator.paginate_queryset(assignments, request)
        serializer = AssignmentSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = AssignmentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        assignment = serializer.save(created_by=request.user)
        return Response(AssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)

@extend_schema_view(
    get=extend_schema(summary="View assignment", tags=["Mentor Assignments"]),
    patch=extend_schema(summary="Update assignment", request=AssignmentSerializer, tags=["Mentor Assignments"]),
    delete=extend_schema(summary="Archive assignment", tags=["Mentor Assignments"]),
)
class AssignmentDetailView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    lookup_url_kwarg = "assignment_id"
    serializer_class = AssignmentSerializer

    def get_object(self, assignment_id):
        try:
            return Assignment.objects.get(id=assignment_id, is_deleted=False)
        except Assignment.DoesNotExist:
            return None

    def get(self, request, assignment_id):
        assignment = self.get_object(assignment_id)
        if not assignment:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AssignmentSerializer(assignment).data, status=status.HTTP_200_OK)

    def patch(self, request, assignment_id):
        assignment = self.get_object(assignment_id)
        if not assignment:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        if assignment.status in ("closed", "archived"):
            return Response({"detail": "Cannot modify a %s assignment." % assignment.status}, status=status.HTTP_409_CONFLICT)
        serializer = AssignmentSerializer(assignment, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(AssignmentSerializer(assignment).data, status=status.HTTP_200_OK)

    def delete(self, request, assignment_id):
        assignment = self.get_object(assignment_id)
        if not assignment:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        if assignment.submissions.exists():
            assignment.status = "archived"
            assignment.save(update_fields=["status", "updated_at"])
            return Response({"detail": "Assignment archived."}, status=status.HTTP_200_OK)
        assignment.soft_delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

@extend_schema(summary="Publish assignment", tags=["Mentor Assignments"])
class AssignmentPublishView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(id=assignment_id, created_by=request.user, is_deleted=False)
        except Assignment.DoesNotExist:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        if assignment.status == "published":
            return Response({"detail": "Assignment already published."}, status=status.HTTP_409_CONFLICT)
        assignment.status = "published"
        assignment.save(update_fields=["status", "updated_at"])
        return Response({"detail": "Assignment published."}, status=status.HTTP_200_OK)

@extend_schema(summary="Close submissions", tags=["Mentor Assignments"])
class AssignmentCloseView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(id=assignment_id, created_by=request.user, is_deleted=False)
        except Assignment.DoesNotExist:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        if assignment.status == "closed":
            return Response({"detail": "Assignment already closed."}, status=status.HTTP_409_CONFLICT)
        assignment.status = "closed"
        assignment.save(update_fields=["status", "updated_at"])
        return Response({"detail": "Submissions closed."}, status=status.HTTP_200_OK)

@extend_schema(summary="List student submissions", tags=["Mentor Assignments"])
class AssignmentSubmissionsView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(id=assignment_id, created_by=request.user, is_deleted=False)
        except Assignment.DoesNotExist:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        submissions = assignment.submissions.filter(is_deleted=False).order_by("-submitted_at")
        paginator = StandardPagination()
        page = paginator.paginate_queryset(submissions, request)
        serializer = AssignmentSubmissionSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

@extend_schema(summary="View submission", tags=["Mentor Assignments"])
class AssignmentSubmissionDetailView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = AssignmentSubmissionSerializer

    def get(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(id=submission_id, assignment_id=assignment_id, is_deleted=False)
        except AssignmentSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)
        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()
        return Response(AssignmentSubmissionSerializer(submission).data, status=status.HTTP_200_OK)

@extend_schema(summary="Evaluate submission", tags=["Mentor Assignments"])
class GradeSubmissionView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]
    serializer_class = GradeSubmissionSerializer

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(id=submission_id, assignment_id=assignment_id, is_deleted=False)
        except AssignmentSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)
        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()
        if submission.status == "finalized":
            return Response({"detail": "Submission already finalized."}, status=status.HTTP_409_CONFLICT)
        serializer = GradeSubmissionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        marks = serializer.validated_data["marks_obtained"]
        if marks > submission.assignment.total_marks:
            return Response({"detail": "Marks obtained exceed total marks."}, status=status.HTTP_400_BAD_REQUEST)
        submission.marks_obtained = marks
        submission.feedback = serializer.validated_data.get("feedback", "")
        submission.status = serializer.validated_data.get("status", "graded")
        submission.graded_by = request.user
        submission.graded_at = timezone.now()
        submission.save()
        return Response(AssignmentSubmissionSerializer(submission).data, status=status.HTTP_200_OK)

@extend_schema(summary="Provide feedback", tags=["Mentor Assignments"])
class SubmissionFeedbackView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(id=submission_id, assignment_id=assignment_id, is_deleted=False)
        except AssignmentSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)
        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()
        feedback = request.data.get("feedback", "")
        submission.feedback = feedback
        submission.save(update_fields=["feedback", "updated_at"])
        return Response({"detail": "Feedback provided."}, status=status.HTTP_200_OK)

@extend_schema(summary="Request correction", tags=["Mentor Assignments"])
class RequestResubmissionView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def post(self, request, assignment_id, submission_id):
        try:
            submission = AssignmentSubmission.objects.get(id=submission_id, assignment_id=assignment_id, is_deleted=False)
        except AssignmentSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)
        if str(submission.assignment.created_by_id) != str(request.user.id):
            return _forbidden_response()
        if submission.assignment.status == "closed":
            return Response({"detail": "Assignment has been closed."}, status=status.HTTP_409_CONFLICT)
        if not submission.assignment.allow_resubmission:
            return Response({"detail": "Resubmission not allowed for this assignment."}, status=status.HTTP_409_CONFLICT)
        submission.status = "resubmission_requested"
        submission.save(update_fields=["status", "updated_at"])
        return Response({"detail": "Resubmission requested."}, status=status.HTTP_200_OK)

@extend_schema(summary="View submission statistics", tags=["Mentor Assignments"])
class AssignmentStatisticsView(APIView):
    permission_classes = [IsMentor, IsAssignmentOwner]

    def get(self, request, assignment_id):
        try:
            assignment = Assignment.objects.get(id=assignment_id, created_by=request.user, is_deleted=False)
        except Assignment.DoesNotExist:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)
        submissions = assignment.submissions.filter(is_deleted=False)
        total = submissions.count()
        graded = submissions.filter(status="graded").count()
        return Response({
            "assignment_id": str(assignment.id),
            "total_submissions": total,
            "graded": graded,
            "pending": total - graded,
        }, status=status.HTTP_200_OK)

@extend_schema(summary="View submissions awaiting grading", tags=["Mentor Assignments"])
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
        page = paginator.paginate_queryset(submissions, request)
        serializer = AssignmentSubmissionSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
