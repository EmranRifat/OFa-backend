from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied

class IsAdminOrSuperadmin(permissions.BasePermission):
    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            raise PermissionDenied({
                "status"    : "failed",
                "status_code": 401,
                "message"   : "Access denied.",
                "reason"    : "User is not authenticated."
            })

        # Check if the user has either 'Master Admin' or 'Super Admin' role
        has_role = request.user.roles.filter(role__name__in=['Master Admin', 'Super Admin']).exists()
        if not has_role:
            raise PermissionDenied({
                "status"        : "failed",
                "status_code"   : 403,
                "message"       : "User does not have the required role.",
            })

        return True  # Permission granted
    
class IsSuperadmin(permissions.BasePermission):
    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            raise PermissionDenied({
                "status"    : "failed",
                "status_code": 401,
                "message"   : "Access denied.",
                "reason"    : "User is not authenticated."
            })

        # Check if the user has 'Super Admin' role
        has_role = request.user.roles.filter(role__name='Super Admin').exists()
        if not has_role:
            raise PermissionDenied({
                "status"        : "failed",
                "status_code"   : 403,
                "message"       : "User does not have the required Super Admin role.",
            })

        return True  # Permission granted
    
class IsMasterAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            raise PermissionDenied({
                "status"    : "failed",
                "status_code": 401,
                "message"   : "Access denied.",
                "reason"    : "User is not authenticated."
            })

        # Check if the user has 'Master Admin' role
        has_role = request.user.roles.filter(role__name='Master Admin').exists()
        if not has_role:
            raise PermissionDenied({
                "status"        : "failed",
                "status_code"   : 403,
                "message"       : "User does not have the required Master Admin role.",
            })

        return True  # Permission granted