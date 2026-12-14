
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from progress.models import AssignmentCompletion
from enrollments.models import Enrollment
from assignments.models import Assignment


class AssignmentCompletionCreateSerializer(serializers.Serializer):
    enrollment = serializers.PrimaryKeyRelatedField(
        queryset=Enrollment.objects.all()
    )

    assignment = serializers.PrimaryKeyRelatedField(
        queryset=Assignment.objects.all()
    )


class AssignmentCompletionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    enrollment = serializers.SerializerMethodField()
    assignment = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentCompletion
        fields = [
            "id",
            "enrollment",
            "assignment",
            "completed_at",
            "is_active",
        ]

        read_only_fields = fields

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field({
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "student": {"type": "string"},
            "course": {"type": "string"},
        },
    })
    def get_enrollment(self, obj):
        return {
            "id": str(obj.enrollment.id),
            "student": (
                obj.enrollment.student.get_full_name()
                or obj.enrollment.student.username
            ),
            "course": obj.enrollment.course.title,
        }

    @extend_schema_field({
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "title": {"type": "string"},
        },
    })
    def get_assignment(self, obj):
        return {
            "id": str(obj.assignment.id),
            "title": obj.assignment.title,
        }
