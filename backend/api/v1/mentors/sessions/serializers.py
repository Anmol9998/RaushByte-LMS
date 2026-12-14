
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field, extend_schema_serializer

from mentors.models import MentorSession


class MentorSessionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    mentor_id = serializers.SerializerMethodField()

    class Meta:
        model = MentorSession
        fields = [
            "id",
            "mentor_id",
            "title",
            "description",
            "course",
            "batch",
            "module_id",
            "lesson_id",
            "scheduled_at",
            "duration_minutes",
            "meeting_platform",
            "meeting_url",
            "status",
            "recording_url",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "mentor_id",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_mentor_id(self, obj) -> str:
        return str(obj.mentor.id)

    def validate_scheduled_at(self, value):
        if value and value <= timezone.now():
            raise serializers.ValidationError(
                "Session cannot be scheduled in the past."
            )
        return value

    def validate(self, attrs):
        scheduled_at = attrs.get(
            "scheduled_at",
            getattr(self.instance, "scheduled_at", None),
        )
        duration = attrs.get(
            "duration_minutes",
            getattr(self.instance, "duration_minutes", 60),
        )

        if scheduled_at and duration:
            end_time = scheduled_at + timedelta(minutes=duration)

            if end_time <= scheduled_at:
                raise serializers.ValidationError(
                    "End time must be after start time."
                )

        return attrs


class SessionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentorSession
        fields = [
            "title",
            "description",
            "course",
            "batch",
            "module_id",
            "lesson_id",
            "scheduled_at",
            "duration_minutes",
            "meeting_platform",
            "meeting_url",
        ]


class SessionActionResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class SessionAttendeesResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField()
    attendees = serializers.ListField(
        child=serializers.DictField()
    )
    count = serializers.IntegerField()


class SessionAttendanceResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField()
    attendance = serializers.ListField(
        child=serializers.DictField()
    )
    count = serializers.IntegerField()


class SessionRecordingResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField()
    recording_url = serializers.CharField()


class SessionRescheduleSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()

    def validate_scheduled_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError(
                "A session cannot be rescheduled to a past time."
            )
        return value
