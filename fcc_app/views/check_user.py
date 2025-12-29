from django.contrib.auth import get_user_model
from rest_framework.response import Response
from rest_framework import status

def validate_user_update_permissions(request, user_id):
    """
    Validates if the current user has permissions to update the target user.

    Args:
        request: The current request object.
        user_id: The ID of the target user to be updated.

    Returns:
        A tuple (is_allowed: bool, target_user: User or None, error_response: Response or None)
    """
    User = get_user_model()

    if user_id and int(user_id) == request.user.id:
        # User is updating their own data
        return True, request.user, None

    if user_id and int(user_id) != request.user.id:
        # User is updating someone else's data
        try:
            target_user = User.objects.get(pk=user_id)

            # Super Admin can edit anyone
            if request.user.roles.filter(role__slug="super_admin").exists():
            
                return True, target_user, None

            # Master Admin permissions
            if request.user.roles.filter(role__name="Master Admin").exists():
                if target_user.roles.filter(role__name="Master Admin").exists():
                    return False, None, Response({
                        "status": "failed",
                        "status_code": status.HTTP_403_FORBIDDEN,
                        "message": "Master Admins cannot edit other Master Admins."
                    }, status=status.HTTP_403_FORBIDDEN)

                if not target_user.roles.filter(role__name__in=["Batch Admin", "General User"]).exists():
                    return False, None, Response({
                        "status": "failed",
                        "status_code": status.HTTP_403_FORBIDDEN,
                        "message": "Master Admins can only edit Batch Admin and General Users."
                    }, status=status.HTTP_403_FORBIDDEN)

                if target_user.lock_profile:
                    return False, None, Response({
                        "status": "failed",
                        "status_code": status.HTTP_403_FORBIDDEN,
                        "message": "The profile is locked. Only Super Admin can edit this user."
                    }, status=status.HTTP_403_FORBIDDEN)

                return True, target_user, None

            # Batch Admin permissions
            if request.user.roles.filter(role__name="Batch Admin").exists():
                if not target_user.roles.filter(role__name="General User").exists():
                    return False, None, Response({
                        "status": "failed",
                        "status_code": status.HTTP_403_FORBIDDEN,
                        "message": "Batch Admin can only edit General Users."
                    }, status=status.HTTP_403_FORBIDDEN)

                if target_user.batch_number != request.user.batch_number:
                    return False, None, Response({
                        "status": "failed",
                        "status_code": status.HTTP_403_FORBIDDEN,
                        "message": "Batch Admin can only edit General Users from their own batch."
                    }, status=status.HTTP_403_FORBIDDEN)

                return True, target_user, None
            #("User is not a Super Admin, Master Admin, or Batch Admin.")
            # All other users are not allowed to edit others
            return False, None, Response({
                "status": "failed",
                "status_code": status.HTTP_403_FORBIDDEN,
                "message": "You do not have permission to perform this action."
            }, status=status.HTTP_403_FORBIDDEN)

        except User.DoesNotExist:
            return False, None, Response({
                "status": "failed",
                "status_code": status.HTTP_404_NOT_FOUND,
                "message": "User not found."
            }, status=status.HTTP_404_NOT_FOUND)