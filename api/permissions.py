from rest_framework import permissions

class IsDoctorUser(permissions.BasePermission):
    """Allows access only to authenticated doctors."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.is_doctor or request.user.is_admin_user))


class IsDoctorOwner(permissions.BasePermission):
    """Allows access only to the doctor who owns the profile or ticket."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.is_doctor or request.user.is_admin_user))

    def has_object_permission(self, request, view, obj):
        if request.user.is_admin_user:
            return True
        if hasattr(obj, 'doctor'):
            return obj.doctor.user == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return False


class IsPatientUser(permissions.BasePermission):
    """Allows access only to authenticated patients."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.is_patient or request.user.is_admin_user))


class IsAdminRole(permissions.BasePermission):
    """Allows access only to Admin or Superuser."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin_user)
