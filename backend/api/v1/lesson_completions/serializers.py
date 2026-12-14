
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from progress.models import LessonCompletion
from enrollments.models import Enrollment
from courses.models import Lesson


class LessonCompletionCreateSerializer(serializers.Serializer):
    enrollment = serializers.PrimaryKeyRelatedField(
        queryset=Enrollment.objects.all()
    )

    lesson = serializers.PrimaryKeyRelatedField(
        queryset=Lesson.objects.all()
    )


class LessonCompletionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    enrollment = serializers.SerializerMethodField()
    lesson = serializers.SerializerMethodField()

    class Meta:
        model = LessonCompletion
        fields = [
            "id",
            "enrollment",
            "lesson",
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
            "module": {"type": "string"},
        },
    })
    def get_lesson(self, obj):
        return {
            "id": str(obj.lesson.id),
            "title": obj.lesson.title,
            "module": obj.lesson.module.title,
        }
