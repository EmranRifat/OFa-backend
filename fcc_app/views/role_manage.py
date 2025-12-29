from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from audit_logs.services.role_assignment_log_service import log_role_assignments
from users.models import Role, User, UserRole
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated

from users.utils.email_utils import send_promotion_email

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def promote_demote_user(request):
    try:
        user_id = request.data.get('user_id')
        roles_to_assign = request.data.get('roles_to_assign', [])
        roles_to_remove = request.data.get('roles_to_remove', [])

        # Validate input
        if not user_id:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "User ID is required"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        target_user = User.objects.filter(id=user_id).first()
        if not target_user:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_404_NOT_FOUND,
                "message"       : "User not found"
            }, status=status.HTTP_404_NOT_FOUND)

        current_user_roles = request.user.roles.values_list('role__name', flat=True)

        # Prevent self-promotion/demotion unless Super Admin
        if user_id == str(request.user.id):
            if 'Super Admin' not in current_user_roles:
                return Response({
                    "status"        : "failed",
                    "status_code"   : status.HTTP_403_FORBIDDEN,
                    "message"       : "You cannot promote or demote your own roles"
                }, status=status.HTTP_403_FORBIDDEN)

        # Determine permissions
        if 'Super Admin' in current_user_roles:
            allowed_roles_to_assign = {'Master Admin', 'Batch Admin'}
            allowed_roles_to_remove = {'Master Admin', 'Batch Admin', 'General User'}
        elif 'Master Admin' in current_user_roles:
            allowed_roles_to_assign = {'Batch Admin'}
            allowed_roles_to_remove = {'Batch Admin', 'General User'}
        else:
            return Response({
                "status": "failed",
                "status_code": status.HTTP_403_FORBIDDEN,
                "message": "You do not have permission to promote or demote users"
            }, status=status.HTTP_403_FORBIDDEN)

        # Validate roles against the database
        valid_roles = Role.objects.values_list('name', flat=True)
        invalid_roles_to_assign = [role for role in roles_to_assign if role not in valid_roles]
        invalid_roles_to_remove = [role for role in roles_to_remove if role not in valid_roles]

        if invalid_roles_to_assign or invalid_roles_to_remove:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : f"Invalid roles provided: {invalid_roles_to_assign + invalid_roles_to_remove}"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Filter roles to assign and remove based on permissions
        roles_to_assign = set(roles_to_assign) & allowed_roles_to_assign
        roles_to_remove = set(roles_to_remove) & allowed_roles_to_remove

        # Check for unauthorized roles in the request
        if set(request.data.get('roles_to_remove', [])) - allowed_roles_to_remove:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_403_FORBIDDEN,
                "message"       : "You do not have permission to remove some of the specified roles."
            }, status=status.HTTP_403_FORBIDDEN)

        # Validate that the target user holds the roles to be removed
        existing_roles = target_user.roles.values_list('role__name', flat=True)
        non_existing_roles_to_remove = [role for role in roles_to_remove if role not in existing_roles]

        if non_existing_roles_to_remove:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : f"This user is not a {', '.join(non_existing_roles_to_remove)}. Cannot remove. Please select valid input."
            }, status=status.HTTP_400_BAD_REQUEST)

        already_assigned_roles = [role for role in roles_to_assign if role in existing_roles]

        if already_assigned_roles:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : f"This user is already a {', '.join(already_assigned_roles)}. Cannot promote to the same role."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Additional checks for Batch Admin role
        if 'Batch Admin' in roles_to_assign and target_user.batch_number is not None:
            if UserRole.objects.filter(user=target_user, role__name="Batch Admin").exists():
                return Response({
                    "status"        : "failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "This user is already a Batch Admin, cannot promote."
                }, status=status.HTTP_400_BAD_REQUEST)

            if UserRole.objects.filter(user__batch_number=target_user.batch_number, role__name="Batch Admin").exists():
                return Response({
                    "status"        : "failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : f"Batch {target_user.batch_number} already has a Batch Admin."
                }, status=status.HTTP_400_BAD_REQUEST)

        # Applying changes
        with transaction.atomic():
            for role_name in roles_to_assign:
                role = Role.objects.get(name=role_name)
                UserRole.objects.get_or_create(user=target_user, role=role)
                
            for role_name in roles_to_remove:
                role = Role.objects.get(name=role_name)
                UserRole.objects.filter(user=target_user, role=role).delete()
                
            # Remove 'General User' if any elevated roles are now assigned
            elevated_roles = {'Batch Admin', 'Master Admin', 'Super Admin'}
            user_current_roles = set(target_user.roles.values_list('role__name', flat=True))
            if elevated_roles & user_current_roles:
                general_user_role = Role.objects.get(name='General User')
                UserRole.objects.filter(user=target_user, role=general_user_role).delete()
            
            # Ensure at least General User role exists if all roles are removed
            if not target_user.roles.exists():
                normal_user_role = Role.objects.get(name='General User')
                UserRole.objects.get_or_create(user=target_user, role=normal_user_role)
                
            log_role_assignments(
                    performed_by=request.user,
                    target_user=target_user,
                    roles_promoted=roles_to_assign,
                    roles_demoted=roles_to_remove
                )
            if roles_to_assign:
                send_promotion_email(
                    request_user=request.user,
                    to_email=target_user.email,
                    promoted_roles=roles_to_assign
                )

        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "Roles updated successfully"
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def promote_demote_user(request):
#     try:
#         user_id = request.data.get('user_id')
#         roles_to_assign = request.data.get('roles_to_assign', [])
#         roles_to_remove = request.data.get('roles_to_remove', [])
        
#         if not user_id:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : "User ID is required"
#             }, status=status.HTTP_400_BAD_REQUEST)
        
#         target_user = User.objects.filter(id=user_id).first()
#         if not target_user:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_404_NOT_FOUND,
#                 "message"       : "User not found"
#             }, status=status.HTTP_404_NOT_FOUND)

#         if user_id == str(request.user.id):
#             if 'Super Admin' not in current_user_roles:
#                 return Response({
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_403_FORBIDDEN,
#                     "message"       : "You cannot promote or demote your own roles"
#                 }, status=status.HTTP_403_FORBIDDEN)
        
#         current_user_roles = request.user.roles.values_list('role__name', flat=True)
        
#         # Check for permission to assign roles
#         if 'Super Admin' in current_user_roles:
#             allowed_roles_to_assign = {'Master Admin', 'Batch Admin'}
#             allowed_roles_to_remove = {'Master Admin', 'Batch Admin', 'General User'}
#         elif 'Master Admin' in current_user_roles:
#             allowed_roles_to_assign = {'Batch Admin'}
#             allowed_roles_to_remove = {'Batch Admin', 'General User'}
#         else:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_403_FORBIDDEN,
#                 "message"       : "You do not have permission to promote or demote users"
#             }, status=status.HTTP_403_FORBIDDEN)

#         # Validate roles against the database
#         valid_roles = Role.objects.values_list('name', flat=True)
#         invalid_roles_to_assign = [role for role in roles_to_assign if role not in valid_roles]
#         invalid_roles_to_remove = [role for role in roles_to_remove if role not in valid_roles]

#         if invalid_roles_to_assign or invalid_roles_to_remove:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : f"Invalid roles provided: {invalid_roles_to_assign + invalid_roles_to_remove}"
#             }, status=status.HTTP_400_BAD_REQUEST)

#         roles_to_assign = set(roles_to_assign) & allowed_roles_to_assign
#         roles_to_remove = set(roles_to_remove) & allowed_roles_to_remove

#         # Validate that the target user actually holds the roles to be removed
#         existing_roles = target_user.roles.values_list('role__name', flat=True)
#         non_existing_roles_to_remove = [role for role in roles_to_remove if role not in existing_roles]

#         if non_existing_roles_to_remove:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : f"This user is not a {', '.join(non_existing_roles_to_remove)}. Cannot remove. Please select valid input."
#             }, status=status.HTTP_400_BAD_REQUEST)

#         already_assigned_roles = [role for role in roles_to_assign if role in existing_roles]

#         if already_assigned_roles:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : f"This user is already a {', '.join(already_assigned_roles)}. Cannot promote to the same role."
#             }, status=status.HTTP_400_BAD_REQUEST)
        
#         # Additional checks for Batch Admin role
#         if 'Batch Admin' in roles_to_assign and target_user.batch_number is not None:
#             if UserRole.objects.filter(user=target_user, role__name="Batch Admin").exists():
#                 return Response({
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_400_BAD_REQUEST,
#                     "message"       : "This user is already a Batch Admin, cannot promote."
#                 }, status=status.HTTP_400_BAD_REQUEST)

#             if UserRole.objects.filter(user__batch_number=target_user.batch_number, role__name="Batch Admin").exists():
#                 return Response({
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_400_BAD_REQUEST,
#                     "message"       : f"A Batch Admin for batch {target_user.batch_number} already exists."
#                 }, status=status.HTTP_400_BAD_REQUEST)

#         # Applying changes
#         with transaction.atomic():
#             for role_name in roles_to_assign:
#                 role = Role.objects.get(name=role_name)
#                 UserRole.objects.get_or_create(user=target_user, role=role)
                
#             for role_name in roles_to_remove:
#                 role = Role.objects.get(name=role_name)
#                 UserRole.objects.filter(user=target_user, role=role).delete()
            
#             if not target_user.roles.exists():
#                 normal_user_role = Role.objects.get(name='General User')
#                 UserRole.objects.get_or_create(user=target_user, role=normal_user_role)

#         return Response({
#             "status"        : "success",
#             "status_code"   : status.HTTP_200_OK,
#             "message"       : "Roles updated successfully"
#         }, status=status.HTTP_200_OK)

#     except Exception as e:
#         return Response({
#             "status"        : "failed",
#             "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
#             "message"       : str(e)
#         }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def get_user_roles(user):
    return set(user.roles.values_list('role__name', flat=True))

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_role_management_api(request):
    user_id = request.query_params.get('user_id')

    if not user_id:
        return Response({
            "status"        : "failed",
            "status_code"   : 400,
            "message"       : "User ID is required.",
            "data"          : []
        }, status=400)

    target_user = User.objects.filter(id=user_id).first()

    if not target_user:
        return Response({
            "status"        : "failed",
            "status_code"   : 404,
            "message"       : "User not found.",
            "data"          : []
        }, status=404)

    # Get roles of the request.user
    request_user_roles = get_user_roles(request.user)

    # Define role hierarchies
    SUPERADMIN = 'Super Admin'
    ADMIN = 'Master Admin'
    REPRESENTATIVE = 'Batch Admin'
    GENERAL_USER = 'General User'
    SUPERUSER = 'Superuser'

    # Get roles of the target user
    target_user_roles = get_user_roles(target_user)

    # Allow Super Admin or Superuser to manage their own roles
    if user_id == str(request.user.id):
        if SUPERADMIN in request_user_roles or SUPERUSER in request_user_roles:
            pass  # Allow editing own roles
        else:
            return Response({
                "status"        : "failed",
                "status_code"   : 403,
                "message"       : "You cannot manage your own roles.",
                "data"          : []
            }, status=403)
    elif not user_id == str(request.user.id):
    # Prevent editing users with the same or higher roles
        if (SUPERADMIN in request_user_roles and SUPERADMIN in target_user_roles) or \
        (ADMIN in request_user_roles and (ADMIN in target_user_roles or SUPERADMIN in target_user_roles)):
            return Response({
                "status"        : "failure",
                "status_code"   : 403,
                "message"       : "Cannot promote or demote users with the same or higher roles.",
                "data"          : []
            }, status=403)
            
        if SUPERUSER in target_user_roles:
            return Response({
                "status"        : "failure",
                "status_code"   : 403,
                "message"       : "Cannot promote or demote a Superuser.",
                "data"          : []
            }, status=403)

    # If the request.user does not have superadmin or admin roles
    if SUPERADMIN not in request_user_roles and ADMIN not in request_user_roles:
        return Response({
            "status"        : "failure",
            "status_code"   : 403,
            "message"       : "You are not acceptable to use this API.",
            "data"          : []
        }, status=403)

    actions = []

    if SUPERADMIN in request_user_roles:
        # Super Admin can manage admin and representative roles
        if ADMIN not in target_user_roles:
            actions.append({"action_name": "Add Master Admin"})
        if REPRESENTATIVE not in target_user_roles:
            actions.append({"action_name": "Add Batch Admin"})
        if ADMIN in target_user_roles:
            actions.append({"action_name": "Remove Master Admin"})
        if REPRESENTATIVE in target_user_roles:
            actions.append({"action_name": "Remove Batch Admin"})

    elif ADMIN in request_user_roles:
        # Master Admin can manage only representative roles
        if REPRESENTATIVE not in target_user_roles:
            actions.append({"action_name": "Add Batch Admin"})
        if REPRESENTATIVE in target_user_roles:
            actions.append({"action_name": "Remove Batch Admin"})

    return Response({
        "status"        : "success",
        "status_code"   : 200,
        "message"       : "Actions retrieved successfully.",
        "data"          : actions
    }, status=200)

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def promote_demote_user(request):
#     try:
#         user_id = request.data.get('user_id')
#         roles_to_assign = request.data.get('roles_to_assign', [])
#         roles_to_remove = request.data.get('roles_to_remove', [])
        
#         if not user_id:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : "User ID is required"}, status=status.HTTP_400_BAD_REQUEST)
        
#         target_user = User.objects.filter(id=user_id).first()
#         if not target_user:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_404_NOT_FOUND,
#                 "message"       : "User not found"}, status=status.HTTP_404_NOT_FOUND)

#         current_user_roles = request.user.roles.values_list('role__name', flat=True)
        
#         # Check for permission to assign roles
#         if 'Super Admin' in current_user_roles:
#             allowed_roles_to_assign = {'Master Admin', 'Batch Admin'}
#             allowed_roles_to_remove = {'Master Admin', 'Batch Admin', 'General User'}
#         elif 'Master Admin' in current_user_roles:
#             allowed_roles_to_assign = {'Batch Admin'}
#             allowed_roles_to_remove = {'Batch Admin', 'General User'}
#         else:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_403_FORBIDDEN,
#                 "message"       : "You do not have permission to promote or demote users"}, status=status.HTTP_403_FORBIDDEN)

#         # #("Roles to Assign:", roles_to_assign)
#         # Validate roles against the database
#         valid_roles = Role.objects.values_list('name', flat=True)
#         # #("Valid Roles:", valid_roles)
#         invalid_roles_to_assign = [role for role in roles_to_assign if role not in valid_roles]
#         invalid_roles_to_remove = [role for role in roles_to_remove if role not in valid_roles]

#         if invalid_roles_to_assign or invalid_roles_to_remove:
#             return Response({
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_400_BAD_REQUEST,
#                 "message"       : f"Invalid roles provided: {invalid_roles_to_assign + invalid_roles_to_remove}"},
#                 status=status.HTTP_400_BAD_REQUEST)

#         roles_to_assign = set(roles_to_assign) & allowed_roles_to_assign
#         roles_to_remove = set(roles_to_remove) & allowed_roles_to_remove

#         if 'Batch Admin' in roles_to_assign and target_user.batch_number is not None:

#             if UserRole.objects.filter(user=target_user, role__name="Batch Admin").exists():
#                 return Response({
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_400_BAD_REQUEST,
#                     "message"         : "This user is already a Batch Admin, cannot promote."
#                 }, status=status.HTTP_400_BAD_REQUEST)
                
#             if UserRole.objects.filter(user__batch_number=target_user.batch_number, role__name="Batch Admin").exists():
#                 return Response({
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_400_BAD_REQUEST,
#                     "message"         : f"A Batch Admin for batch {target_user.batch_number} already exists."
#                 }, status=status.HTTP_400_BAD_REQUEST)

#         # Applying changes
#         with transaction.atomic():
#             for role_name in roles_to_assign:
#                 role = Role.objects.get(name=role_name)
#                 UserRole.objects.get_or_create(user=target_user, role=role)
                
#             for role_name in roles_to_remove:
#                 role = Role.objects.get(name=role_name)
#                 UserRole.objects.filter(user=target_user, role=role).delete()
            
#             if not target_user.roles.exists():
#                 normal_user_role = Role.objects.get(name='General User')
#                 UserRole.objects.get_or_create(user=target_user, role=normal_user_role)

#         return Response({
#             "status"        : "success",
#             "status_code"   : status.HTTP_200_OK,
#             "message"       : "Roles updated successfully"}, status=status.HTTP_200_OK
#                         )

#     except Exception as e:
#         return Response({
#             "status"        : "failed",
#             "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
#             "message"       : str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
#                         )