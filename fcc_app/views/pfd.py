from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.utils.timezone import now
from audit_logs.services.profession_log_service import get_profession_old_data, log_profession_change
from fcc_app.models import Profession, Achievement, ProfessionSubType, ProfessionType
from django.db import transaction
from fcc_app.views.check_user import validate_user_update_permissions
from users.models import User
from django.core.exceptions import PermissionDenied
from ..services.validation_service import DynamicValidationService


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_professions(request):
    user_id = request.data.get('user_id')

    if not user_id:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "The 'user_id' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        user_id = int(user_id)
    except ValueError:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    professions_data = request.data.get('professions')
    achievements_data = request.data.get('achievement')

    if not professions_data:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "The 'professions' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not achievements_data:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "The 'achievement' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not isinstance(professions_data, list):
        professions_data = [professions_data]

    try:
        response_data = []
        achievement_title = achievements_data.get('title')
        achievement_awards = achievements_data.get('awards')

        with transaction.atomic():
            for profession_data in professions_data:
                profession_id = profession_data.get('id')
                organization_name = profession_data.get('organization_name')
                department = profession_data.get('department')
                designation = profession_data.get('designation')
                from_year = profession_data.get('from_year' , None)
                to_year = profession_data.get('to_year' , None)
                current = profession_data.get('current', False)
                profession_type_id = profession_data.get('profession_type_id', None)
                location = profession_data.get('location', None)
                custom_profession_type = profession_data.get('custom_profession_type', None)
                custom_sub_type_input = profession_data.get('custom_profession_sub_type')
                sub_type_id_input = profession_data.get('profession_sub_type_id')

                if to_year and to_year < from_year:
                    return Response({
                        "status": "failed",
                        "status_code": status.HTTP_400_BAD_REQUEST,
                        "message": "To year must be greater than or equal to From year."
                    }, status=status.HTTP_400_BAD_REQUEST)

                # Prepare data for dynamic validation
                validation_data = {
                    'organization_name': organization_name,
                    'department': department,
                    'designation': designation,
                    'from_year': from_year,
                    'to_year': to_year,
                    'current': current,
                    'location': location,
                    'profession_type': profession_type_id,
                    'profession_subtype': sub_type_id_input,
                    'custom_profession_type': custom_profession_type,
                    'custom_profession_subtype': custom_sub_type_input
                }
                
                # Dynamic validation for Profession
                is_valid, errors = DynamicValidationService.validate_model_data(
                    'Profession', 
                    validation_data, 
                    exclude_fields=['user']  # User validation handled separately
                )
                
                if not is_valid:
                    return DynamicValidationService.create_error_response(
                        errors, 
                        f"Validation failed for profession entry {i+1}. Please check the required fields."
                    )

                # Resolve profession type
                profession_type = None
                if profession_type_id:
                    try:
                        profession_type = ProfessionType.objects.get(id=profession_type_id)
                        #(f"Profession Type: {profession_type.name}")
                    except ProfessionType.DoesNotExist:
                        return Response({
                            "status": "failed",
                            "message": f"ProfessionType with id {profession_type_id} does not exist."
                        }, status=status.HTTP_400_BAD_REQUEST)

                # ✅ Subtype overwrite logic
                profession_sub_type = None
                custom_profession_sub_type_value = None

                if custom_sub_type_input:
                    # Use custom, ignore ID
                    custom_profession_sub_type_value = custom_sub_type_input
                    profession_sub_type = None
                elif sub_type_id_input:
                    try:
                        profession_sub_type = ProfessionSubType.objects.get(id=sub_type_id_input)
                        custom_profession_sub_type_value = None
                    except ProfessionSubType.DoesNotExist:
                        return Response({
                            "status": "failed",
                            "message": f"ProfessionSubType with id {sub_type_id_input} does not exist."
                        }, status=status.HTTP_400_BAD_REQUEST)

                if profession_id:
                    # Update

                    profession = Profession.objects.filter(id=profession_id, user=target_user).first()
                    if not profession:
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_404_NOT_FOUND,
                            "message": f"No profession found with id {profession_id}."
                        }, status=status.HTTP_404_NOT_FOUND)

                    profession_before = get_profession_old_data(profession_id)
                    
                    profession.organization_name = organization_name
                    profession.department = department
                    profession.designation = designation
                    profession.from_year = from_year
                    profession.to_year = to_year
                    profession.current = current
                    profession.profession_type = profession_type
                    # #(f"Profession Type: {profession.profession_type.name if profession.profession_type else 'None'}")
                    profession.profession_subtype = profession_sub_type
                    profession.custom_profession_type = custom_profession_type
                    profession.custom_profession_subtype = custom_profession_sub_type_value
                    profession.location = location
                    profession.save()

                    profession_after = get_profession_old_data(profession.id)
                    log_profession_change(
                        performed_by=request.user,
                        target_user=target_user,
                        operation='update',
                        instance_before=profession_before,
                        instance_after=profession_after
                    )
                    message = "Profession updated successfully."
                else:
                    # Create
                    exists = Profession.objects.filter(
                        user=target_user,
                        organization_name=organization_name,
                        department=department,
                        designation=designation,
                        is_deleted = False,
                    ).exists()

                    if exists:
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_409_CONFLICT,
                            "message": "Duplicate profession entry found."
                        }, status=status.HTTP_409_CONFLICT)

                    profession = Profession.objects.create(
                        user=target_user,
                        organization_name=organization_name,
                        department=department,
                        designation=designation,
                        from_year=from_year,
                        to_year=to_year,
                        current=current,
                        profession_type=profession_type,
                        profession_subtype=profession_sub_type,
                        custom_profession_type=custom_profession_type,
                        custom_profession_subtype=custom_profession_sub_type_value,
                        location=location
                    )

                    log_profession_change(
                        performed_by=request.user,
                        target_user=target_user,
                        operation='create',
                        instance_after=profession
                    )
                    
                    message = "New profession created successfully."
                response_data.append({
                    "id": profession.id,
                    "message": message
                })

            # Process Achievement
            achievement, created = Achievement.objects.update_or_create(
                user=target_user,
                defaults={
                    'title': achievement_title,
                    'awards': achievement_awards
                }
            )
            achievement_message = "Achievement updated successfully." if not created else "Achievement created successfully."

            return Response({
                "status": "success",
                "status_code": status.HTTP_200_OK,
                "message": "Professions and achievement processed successfully.",
                "professions": response_data,
                "achievement_message": achievement_message
            }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_self_professions(request):

    try:
        # Get user_id from request parameters (if provided)
        user_id = request.query_params.get('user_id', None)

        if user_id:
            # Attempt to retrieve the user by ID
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return Response(
                    {
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : f"User with id {user_id} does not exist."
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            # Default to the logged-in user if user_id is not provided
            user = request.user

        # Fetch all profession records for the specified user
        professions = Profession.objects.filter(user=user , is_deleted=False).order_by('-current', '-from_year')

        # Fetch corresponding achievement for the user
        achievement = Achievement.objects.filter(user=user).first()

        # Serialize the professions with their achievements
        profession_list = []
        for profession in professions:
            # profession_list.append({
            #     "id"                : profession.id,
            #     "organization_name"  : profession.organization_name or "",
            #     "department"        : profession.department or "",
            #     "designation"       : profession.designation or "",
            #     "from_year"         : profession.from_year or "",
            #     "to_year"           : profession.to_year or "",
            #     "current"           : profession.current,
            #     "profession_type" : profession.profession_type.name if profession.profession_type else "",
            #     "profession_type_id": profession.profession_type.id if profession.profession_type else None,
            #     "profession_sub_type": profession.profession_subtype.name if profession.profession_subtype else "",
            #     "profession_sub_type_id": profession.profession_subtype.id if profession.profession_subtype else None,
            #     "custom_profession_type": profession.custom_profession_type or "",
            #     "custom_profession_sub_type": profession.custom_profession_subtype or "",
            #     "location"          : profession.location or "",
            # })
            profession_list.append({
            "id": profession.id,
            "organization_name": profession.organization_name,
            "department": profession.department,
            "designation": profession.designation,
            "from_year": profession.from_year,
            "to_year": profession.to_year,
            "current": profession.current,
            "profession_type": profession.profession_type.name if profession.profession_type else "",
            "profession_type_id": profession.profession_type.id if profession.profession_type else None,
            "profession_sub_type": profession.profession_subtype.name if profession.profession_subtype else "",
            "profession_sub_type_id": profession.profession_subtype.id if profession.profession_subtype else None,
            "custom_profession_type": profession.custom_profession_type or "",
            "custom_profession_sub_type": "" if profession.profession_subtype else profession.custom_profession_subtype or "",
            "location": profession.location,
        })


        if not profession_list:
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "No profession records found.",
                    "achievement_data": {
                        "title" : achievement.title if achievement else "",
                        "awards": achievement.awards if achievement else "",
                    },
                    "profession_data": []
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Profession records retrieved successfully.",
                "achievement_data": {
                    "title" : achievement.title if achievement else "",
                    "awards": achievement.awards if achievement else "",
                },
                "profession_data": profession_list
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {
                "status"        : "failed",
                "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
                "message"       : f"An error occurred: {str(e)}"
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_profession(request):
    
    profession_id   = request.data.get('profession_id')
    user_id         = request.data.get('user_id')

    if not profession_id:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Profession ID is required."
        }, status=status.HTTP_400_BAD_REQUEST)
        
    # #("User ID: ", user_id)
    # #("Request User ID: ", request.user.id)
    try:
        if user_id:
            
            if user_id and int(user_id) == request.user.id:
                # #("INSIDE IF")
                target_user = request.user
                profession = Profession.objects.get(id=profession_id, user=target_user)
                
                if not profession:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "Education record not found."
                    }, status=status.HTTP_404_NOT_FOUND)
            
            else:
    # Check if the user has roles "Master Admin" or "Super Admin"
                if not request.user.roles.filter(role__name__in=["Master Admin", "Super Admin"]).exists():
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_403_FORBIDDEN,
                        "message"       : "You do not have permission to perform this action."
                    }, status=status.HTTP_403_FORBIDDEN)

                try:
                    target_user = User.objects.get(pk=user_id)

                    # Check if the target user's profile is locked
                    if target_user.lock_profile:
                        # If request.user role is "Master Admin" but not "Super Admin"
                        if request.user.roles.filter(role__name="Master Admin").exists() and not request.user.roles.filter(role__name="Super Admin").exists():
                            return Response({
                                "status"        : "failed",
                                "status_code"   : status.HTTP_403_FORBIDDEN,
                                "message"       : "The profile is locked. Only Super Admin can edit this user."
                            }, status=status.HTTP_403_FORBIDDEN)

                except User.DoesNotExist:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "User not found."
                    }, status=status.HTTP_404_NOT_FOUND)
                profession = Profession.objects.get(id=profession_id, user=target_user)
                
                if not profession:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "Profession record not found."
                    }, status=status.HTTP_404_NOT_FOUND)
        else:
            # Attempt to find the Profession record by ID for the logged-in user
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "User ID is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Soft delete the found Profession record
        profession.is_deleted = True
        profession.deleted_at = now()
        profession.deleted_by = request.user
        profession.save()

        # try:
        #     profile_completion = ProfileCompletion.objects.get(user=target_user)
            
        #     if not profile_completion:
        #         pass
        #     elif profile_completion:
        #         profile_completion.calculate_completion_percentage()
                
        # except ProfileCompletion.DoesNotExist:
        #     pass  # Handle users without a profile completion record if needed
        
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "Profession record deleted successfully."
        }, status=status.HTTP_200_OK)

    except User.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "User not found."
        }, status=status.HTTP_404_NOT_FOUND)

    except Profession.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "Profession record not found."
        }, status=status.HTTP_404_NOT_FOUND)

    except PermissionDenied as pd:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_403_FORBIDDEN,
            "message"       : str(pd)
        }, status=status.HTTP_403_FORBIDDEN)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)