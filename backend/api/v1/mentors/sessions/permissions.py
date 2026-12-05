from rest_framework.permissions import BasePermission
from mentors.models import MentorSession


class IsMentor(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and getattr(user, "role", "") == "mentor"


class IsSessionOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user.is_authenticated and getattr(user, "role", "") == "mentor"):
            return False
        return str(obj.mentor_id) == str(user.id)
