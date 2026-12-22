from rest_framework.parsers import (
    MultiPartParser,
    FormParser,
    JSONParser,
)
from rest_framework import generics
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)

from courses.models import Course, Module, Lesson, LessonResource
from mentors.models import MentorCourseAssignment
from .serializers import (
    CourseSerializer,
    ModuleSerializer,
    LessonSerializer,
    LessonResourceSerializer,
)
from .permissions import IsAdminRole


def filter_course_content_access(queryset, user, course_lookup):
    """
    Restrict mentors to actively assigned courses.
    Restrict students to courses with active enrollments.
    Admins and other roles retain their existing queryset.
    """

    user_role = getattr(user, "role", "")

    if user_role == "mentor":
        filters = {
            f"{course_lookup}__mentor_assignments__mentor": user,
            f"{course_lookup}__mentor_assignments__is_active": True,
            f"{course_lookup}__mentor_assignments__is_deleted": False,
        }

        return queryset.filter(**filters).distinct()

    if user_role == "student":
        filters = {
            f"{course_lookup}__enrollments__student": user,
            f"{course_lookup}__enrollments__is_active": True,
            f"{course_lookup}__enrollments__status__in": [
                "enrolled",
                "in_progress",
                "completed",
            ],
        }

        return queryset.filter(**filters).distinct()

    return queryset


class CourseListCreateView(generics.ListCreateAPIView):
    serializer_class = CourseSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Course.objects.all().order_by("-created_at")

        # Admins can see all courses
        if user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin":
            return queryset

        # Mentors can see only actively assigned courses
        if getattr(user, "role", "") == "mentor":
            assigned_course_ids = list(
                MentorCourseAssignment.objects.filter(
                    mentor=user,
                    is_active=True,
                ).values_list("course_id", flat=True)
            )

            return queryset.filter(id__in=assigned_course_ids)

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        serializer.save()


class CourseDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CourseSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Course.objects.all()

        # Admins can access all courses
        if user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin":
            return queryset

        # Mentors can access only actively assigned courses
        if getattr(user, "role", "") == "mentor":
            assigned_course_ids = list(
                MentorCourseAssignment.objects.filter(
                    mentor=user,
                    is_active=True,
                ).values_list("course_id", flat=True)
            )

            return queryset.filter(id__in=assigned_course_ids)

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class ModuleListCreateView(generics.ListCreateAPIView):
    serializer_class = ModuleSerializer

    def get_queryset(self):
        queryset = Module.objects.all().order_by("order")

        course_id = self.request.query_params.get("course_id")
        if course_id:
            queryset = queryset.filter(course=course_id)

        return filter_course_content_access(
            queryset,
            self.request.user,
            "course",
        )

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        course_id = self.request.data.get("course")
        course = get_object_or_404(Course, pk=course_id)
        serializer.save(course=course)


class ModuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ModuleSerializer

    def get_queryset(self):
        queryset = Module.objects.all()

        return filter_course_content_access(
            queryset,
            self.request.user,
            "course",
        )

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class LessonListCreateView(generics.ListCreateAPIView):
    serializer_class = LessonSerializer

    def get_queryset(self):
        queryset = Lesson.objects.all().order_by("order")

        module_id = self.request.query_params.get("module_id")
        if module_id:
            queryset = queryset.filter(module=module_id)

        return filter_course_content_access(
            queryset,
            self.request.user,
            "module__course",
        )

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        module_id = self.request.data.get("module")
        module = get_object_or_404(Module, pk=module_id)
        serializer.save(module=module)


class LessonDetailView(generics.RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        queryset = Lesson.objects.all()

        return filter_course_content_access(
            queryset,
            self.request.user,
            "module__course",
        )

    serializer_class = LessonSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_destroy(self, instance):
        # Store the file information before deleting the lesson
        file_name = instance.file.name if instance.file else None
        file_storage = instance.file.storage if instance.file else None

        # Delete the lesson from the database
        super().perform_destroy(instance)

        # Delete the uploaded file from Cloudflare R2
        if file_name and file_storage:
            try:
                file_storage.delete(file_name)
            except Exception:
                import logging

                logging.getLogger(__name__).exception(
                    "Failed to delete lesson file from storage: %s", file_name
                )


class LessonResourceListCreateView(generics.ListCreateAPIView):
    serializer_class = LessonResourceSerializer

    def get_queryset(self):
        queryset = LessonResource.objects.all().order_by("order")

        lesson_id = self.request.query_params.get("lesson_id")
        if lesson_id:
            queryset = queryset.filter(lesson=lesson_id)

        return filter_course_content_access(
            queryset,
            self.request.user,
            "lesson__module__course",
        )

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        lesson_id = self.request.data.get("lesson")
        lesson = get_object_or_404(Lesson, pk=lesson_id)
        serializer.save(lesson=lesson)


class LessonResourceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LessonResourceSerializer

    def get_queryset(self):
        queryset = LessonResource.objects.all()

        return filter_course_content_access(
            queryset,
            self.request.user,
            "lesson__module__course",
        )

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]
