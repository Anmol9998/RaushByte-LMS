from django.urls import include, re_path

urlpatterns = [
    re_path(r"^profile/", include("api.v1.mentors.profile.urls")),
    re_path(r"^onboarding/", include("api.v1.mentors.onboarding.urls")),
    re_path(r"^courses/", include("api.v1.mentors.courses.urls")),
    re_path(r"^students/", include("api.v1.mentors.students.urls")),
    re_path(r"^batches/", include("api.v1.mentors.batches.urls")),
    re_path(r"^sessions/", include("api.v1.mentors.sessions.urls")),
    re_path(r"^assignments/", include("api.v1.mentors.assignments.urls")),
    re_path(r"^quizzes/", include("api.v1.mentors.quizzes.urls")),
    re_path(r"^attendance/", include("api.v1.mentors.attendance.urls")),
    re_path(r"^progress/", include("api.v1.mentors.progress.urls")),
]
