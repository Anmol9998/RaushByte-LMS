from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from assignments.models import Assignment


class AssignmentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()
    module = serializers.SerializerMethodField()
    mentor = serializers.SerializerMethodField()

    class Meta:
        model = Assignment
        fields = [
            "id",
            "course",
            "module",
            "mentor",
            "title",
            "description",
            "total_marks",
            "passing_marks",
            "due_date",
            "allow_resubmission",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_course(self, obj):
        if not obj.course:
            return None

        return {
            "id": str(obj.course_id),
            "title": obj.course.title,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_module(self, obj):
        if not obj.module:
            return None

        return {
            "id": str(obj.module_id),
            "title": obj.module.title,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_mentor(self, obj):
        mentor = obj.created_by

        if not mentor:
            return None

        return {
            "id": str(obj.created_by_id),
            "name": mentor.get_full_name() or mentor.username,
            "email": mentor.email,
        }
