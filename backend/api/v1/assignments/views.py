from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import extend_schema, extend_schema_view
from assignments.models import Assignment
from .serializers import AssignmentSerializer
from .permissions import IsAdminRole

@extend_schema_view(
    get=extend_schema(
        operation_id="mentor_assignment_list",
        summary="List mentor assignments",
        tags=["Mentor Assignments"],
    ),
    post=extend_schema(
        operation_id="mentor_assignment_create",
        summary="Create mentor assignment",
        tags=["Mentor Assignments"],
    ),
)
class AssignmentListCreateView(generics.ListCreateAPIView):
    serializer_class = AssignmentSerializer

    def get_queryset(self):
        queryset = Assignment.objects.select_related("module", "mentor").all().order_by("-created_at")

        module_id = self.request.query_params.get("module_id")
        if module_id:
            queryset = queryset.filter(module_id=module_id)

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        serializer.save(mentor=self.request.user)


@extend_schema_view(
    get=extend_schema(
        operation_id="mentor_assignment_detail",
        summary="Retrieve mentor assignment",
        tags=["Mentor Assignments"],
    ),
    put=extend_schema(
        operation_id="mentor_assignment_update",
        summary="Update mentor assignment",
        tags=["Mentor Assignments"],
    ),
    delete=extend_schema(
        operation_id="mentor_assignment_delete",
        summary="Delete mentor assignment",
        tags=["Mentor Assignments"],
    ),
)
class AssignmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Assignment.objects.select_related("module", "mentor").all()
    serializer_class = AssignmentSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]