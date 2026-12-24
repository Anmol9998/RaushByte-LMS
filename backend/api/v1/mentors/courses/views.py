from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.exceptions import NotFound

from courses.models import Course
from mentors.models import MentorCourseAssignment

from .serializers import (
    MentorCourseSerializer,
    MentorCourseAssignmentSerializer,
    AssignMentorToCourseSerializer,
)

from django.contrib.auth import get_user_model

from enrollments.models.enrollment import Enrollment as ProgressEnrollment
from progress.models.progress import Progress
from progress.models.lesson_completion import LessonCompletion
from quizzes.models.quiz_attempt import QuizAttempt
from quizzes.models.quiz_result import QuizResult
from assignments.models import Assignment
from submissions.models import Submission
from .permissions import IsMentor, IsAssignedCourseMentor


@extend_schema_view(
    get=extend_schema(
        summary="List assigned courses",
        responses={
            200: MentorCourseSerializer(many=True),
            401: OpenApiResponse(description="Authentication required"),
            403: OpenApiResponse(description="User is not a mentor"),
        },
        tags=["Mentor Courses"],
    ),
)
class MentorAssignedCoursesView(generics.ListAPIView):
    permission_classes = [IsMentor]
    serializer_class = MentorCourseSerializer

    def get_queryset(self):
        assignments = MentorCourseAssignment.objects.filter(
            mentor=self.request.user,
            is_deleted=False,
            is_active=True,
        ).select_related("course")

        return [assignment.course for assignment in assignments]


@extend_schema_view(
    get=extend_schema(
        summary="View assigned course details",
        responses={
            200: MentorCourseSerializer,
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    ),
    patch=extend_schema(
        summary="Update permitted course information",
        responses={
            200: MentorCourseSerializer,
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    ),
)
class MentorCourseDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    serializer_class = MentorCourseSerializer
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    def get_object(self):
        course_id = self.kwargs.get(self.lookup_url_kwarg)

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            raise NotFound("Course not found.")

        self.check_object_permissions(self.request, course)
        return course


class MentorCourseModulesView(generics.RetrieveAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    @extend_schema(
        summary="View course modules",
        responses={
            200: OpenApiResponse(description="Course modules"),
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    )
    def get(self, request, *args, **kwargs):
        course = self.get_object()
        modules = getattr(course, "modules", None)

        if modules is None:
            return Response(
                {"detail": "Course has no modules."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            [
                {
                    "id": str(module.id),
                    "title": module.title,
                    "order": module.order,
                    "created_at": module.created_at,
                }
                for module in modules.all()
            ],
            status=status.HTTP_200_OK,
        )


class MentorCourseLessonsView(generics.RetrieveAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    @extend_schema(
        summary="View course lessons",
        responses={
            200: OpenApiResponse(description="Course lessons"),
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    )
    def get(self, request, *args, **kwargs):
        course = self.get_object()
        lessons = []

        for module in course.modules.all():
            for lesson in module.lessons.all():
                lessons.append(
                    {
                        "id": str(lesson.id),
                        "module_id": str(module.id),
                        "title": lesson.title,
                        "order": lesson.order,
                    }
                )

        return Response(lessons, status=status.HTTP_200_OK)


class MentorCourseStudentsView(generics.ListAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    @extend_schema(
        summary="View enrolled students of assigned course",
        responses={
            200: OpenApiResponse(description="Enrolled students"),
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    )
    def get(self, request, *args, **kwargs):
        course = self.get_object()

        enrollments = (
            course.enrollments.filter(is_active=True)
            .select_related("student")
            .order_by("-enrolled_at")
        )

        students = []

        for enrollment in enrollments:
            student = enrollment.student

            students.append(
                {
                    "id": str(student.id),
                    "username": student.username,
                    "email": student.email,
                    "first_name": student.first_name,
                    "last_name": student.last_name,
                    "enrolled_at": enrollment.enrolled_at,
                    "progress": str(enrollment.progress),
                    "status": enrollment.status,
                }
            )

        return Response(students, status=status.HTTP_200_OK)


class MentorCourseStatisticsView(generics.RetrieveAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    @extend_schema(
        summary="View course statistics",
        responses={
            200: OpenApiResponse(description="Course statistics"),
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    )
    def get(self, request, *args, **kwargs):
        course = self.get_object()

        total_enrollments = course.enrollments.filter(is_active=True).count()

        return Response(
            {
                "course_id": str(course.id),
                "title": course.title,
                "total_enrolled_students": total_enrollments,
                "is_active": course.is_active,
            },
            status=status.HTTP_200_OK,
        )


class MentorCourseCurriculumView(generics.RetrieveAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    @extend_schema(
        summary="View complete course curriculum",
        responses={
            200: OpenApiResponse(description="Course curriculum"),
            403: OpenApiResponse(description="Course not assigned to mentor"),
            404: OpenApiResponse(description="Course not found"),
        },
        tags=["Mentor Courses"],
    )
    def get(self, request, *args, **kwargs):
        course = self.get_object()
        curriculum = []

        for module in course.modules.all():
            curriculum.append(
                {
                    "module_id": str(module.id),
                    "module_title": module.title,
                    "lessons": [
                        {
                            "id": str(lesson.id),
                            "title": lesson.title,
                            "order": lesson.order,
                        }
                        for lesson in module.lessons.all()
                    ],
                }
            )

        return Response(
            {
                "course_id": str(course.id),
                "title": course.title,
                "curriculum": curriculum,
            },
            status=status.HTTP_200_OK,
        )


class MentorCourseStudentDetailsView(generics.RetrieveAPIView):
    permission_classes = [IsMentor, IsAssignedCourseMentor]
    queryset = Course.objects.all()
    lookup_url_kwarg = "course_id"

    def get(self, request, *args, **kwargs):
        course = self.get_object()
        student_id = kwargs.get("student_id")

        User = get_user_model()

        try:
            student = User.objects.get(id=student_id)
        except User.DoesNotExist:
            raise NotFound("Student not found.")

        # Find this student's enrollment in this course.
        enrollment = ProgressEnrollment.objects.filter(
            student=student,
            course=course,
            is_active=True,
        ).first()

        if enrollment is None:
            raise NotFound("Student is not enrolled in this course.")

        # Student profile.
        profile = {
            "id": str(student.id),
            "username": student.username,
            "email": student.email,
            "first_name": student.first_name,
            "last_name": student.last_name,
            "full_name": (student.get_full_name() or student.username),
        }

        # Course progress.
        progress = Progress.objects.filter(
            enrollment=enrollment,
            is_active=True,
        ).first()

        completed_lesson_records = LessonCompletion.objects.filter(
            enrollment=enrollment,
            is_active=True,
        ).select_related("lesson")

        completed_lesson_ids = {
            str(item.lesson_id) for item in completed_lesson_records
        }

        lessons = []

        for module in course.modules.prefetch_related("lessons").all():
            for lesson in module.lessons.all():
                lessons.append(
                    {
                        "id": str(lesson.id),
                        "title": lesson.title,
                        "module_title": module.title,
                        "completed": str(lesson.id) in completed_lesson_ids,
                    }
                )

        completed_lessons = sum(1 for lesson in lessons if lesson["completed"])

        progress_data = {
            "percentage": (float(progress.progress_percentage) if progress else 0),
            "completed_lessons": completed_lessons,
            "total_lessons": len(lessons),
            "lessons": lessons,
            "status": enrollment.status,
        }

        # Quiz attempts for this student in this course.
        attempts = list(
            QuizAttempt.objects.filter(
                student=student,
                quiz__module__course=course,
            )
            .select_related(
                "quiz",
                "quiz__module",
            )
            .order_by("-started_at")
        )

        results = QuizResult.objects.filter(quiz_attempt__in=attempts)

        result_map = {str(result.quiz_attempt_id): result for result in results}

        quiz_data = []

        for attempt in attempts:
            result = result_map.get(str(attempt.id))

            quiz_data.append(
                {
                    "attempt_id": str(attempt.id),
                    "quiz_id": str(attempt.quiz_id),
                    "quiz_title": attempt.quiz.title,
                    "module_title": attempt.quiz.module.title,
                    "status": attempt.status,
                    "score": attempt.score,
                    "started_at": attempt.started_at,
                    "submitted_at": attempt.submitted_at,
                    "result": (
                        {
                            "total_questions": result.total_questions,
                            "correct_answers": result.correct_answers,
                            "wrong_answers": result.wrong_answers,
                            "total_marks": result.total_marks,
                            "obtained_marks": result.obtained_marks,
                            "percentage": result.percentage,
                            "status": result.status,
                            "completed_at": result.completed_at,
                        }
                        if result
                        else None
                    ),
                }
            )

        # Assignment submissions for this student in this course.
        assignments = Assignment.objects.filter(
            course=course,
            is_deleted=False,
        ).order_by("due_date")

        submissions = Submission.objects.filter(
            student=student,
            assignment__course=course,
            is_active=True,
        ).select_related("assignment")

        submission_map = {
            str(submission.assignment_id): submission for submission in submissions
        }

        assignment_data = []

        for assignment in assignments:
            submission = submission_map.get(str(assignment.id))

            assignment_data.append(
                {
                    "assignment_id": str(assignment.id),
                    "title": assignment.title,
                    "description": assignment.description,
                    "total_marks": assignment.total_marks,
                    "passing_marks": assignment.passing_marks,
                    "due_date": assignment.due_date,
                    "submission": (
                        {
                            "id": str(submission.id),
                            "status": submission.status,
                            "submitted_at": submission.submitted_at,
                            "marks_obtained": submission.marks_obtained,
                            "feedback": submission.feedback,
                            "is_graded": submission.is_graded,
                        }
                        if submission
                        else None
                    ),
                }
            )

        return Response(
            {
                "student": profile,
                "course": {
                    "id": str(course.id),
                    "title": course.title,
                },
                "progress": progress_data,
                "quizzes": quiz_data,
                "assignments": assignment_data,
            },
            status=status.HTTP_200_OK,
        )
