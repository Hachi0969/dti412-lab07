from rest_framework.permissions import BasePermission, SAFE_METHODS


def is_student(user):
    return user.groups.filter(name='Student').exists() or hasattr(user, 'student_profile')


def is_reviewer(user):
    return user.is_staff or user.groups.filter(name='Lecturer').exists()


class IsStudentOrReadOnly(BasePermission):
    """
    Any authenticated user may read. Only students may write, and only to their own
    profile and requests. Staff accounts can write anything, for administration.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        return request.method in SAFE_METHODS or user.is_staff or is_student(user)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS or request.user.is_staff:
            return True
        profile = getattr(obj, 'student', obj)  # a request, or the profile itself
        return profile.user_id == request.user.id


class IsReviewer(BasePermission):
    """Approve / reject is for lecturers and staff, never the applying student."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and is_reviewer(request.user)
