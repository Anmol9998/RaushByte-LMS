from mentors.models import BatchStudent, BatchAnnouncement
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from drf_spectacular.types import OpenApiTypes

class BatchStudentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    student_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = BatchStudent
        fields = ["id", "batch", "student_id", "joined_at", "is_active", "created_at"]
        read_only_fields = ["id", "student_id", "joined_at", "created_at"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_student_id(self, obj) -> str:
        return str(obj.student.id)


class BatchAnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = BatchAnnouncement
        fields = ["id", "title", "content", "is_published", "created_at"]
        read_only_fields = ["id", "created_at"]