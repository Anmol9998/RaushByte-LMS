from rest_framework import generics
from drf_spectacular.utils import extend_schema, extend_schema_view

from assignments.models import Assignment
from .serializers import AssignmentSerializer
from .permissions import IsAdminRole


@extend_schema_view(
    get=extend_schema(
        operation_id="admin_assignment_list",
        summary="List all assignments",
        tags=["Admin Assignments"],
    ),
)
class AssignmentListView(generics.ListAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        queryset = Assignment.objects.filter(is_deleted=False).order_by("-created_at")

        course_id = self.request.query_params.get("course_id")
        module_id = self.request.query_params.get("module_id")

        if course_id:
            queryset = queryset.filter(course_id=course_id)

        if module_id:
            queryset = queryset.filter(module_id=module_id)

        return queryset


@extend_schema_view(
    get=extend_schema(
        operation_id="admin_assignment_detail",
        summary="Retrieve assignment details",
        tags=["Admin Assignments"],
    ),
)
class AssignmentDetailView(generics.RetrieveAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        return Assignment.objects.filter(is_deleted=False)
