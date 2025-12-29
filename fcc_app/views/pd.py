from rest_framework.decorators      import api_view, permission_classes
from rest_framework.permissions     import IsAuthenticated
from rest_framework.response        import Response
from rest_framework import status
from django.utils.timezone import now

from fcc_app.views.check_user import validate_user_update_permissions
from ..models       import PersonalDetails
from datetime       import datetime
from django.db      import transaction
from users.models   import User
from audit_logs.services.personal_log_service import get_personal_old_data, log_personal_details_change
from ..services.validation_service import DynamicValidationService
from ..services.validation_service import DynamicValidationService

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_personal_details(request):
    """
    API endpoint to create or update PersonalDetails for the logged-in user or another user if 'user_id' is provided.
    Master Admin or Super Admin roles are required to update on behalf of another user.
    """
    user_id     = request.data.get('user_id')
    # target_user = request.user
    
    try:
        if user_id:
            user_id = int(user_id)
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    # Extract data from request
    full_name           = request.data.get('full_name')
    date_of_birth       = request.data.get('date_of_birth')
    cell                = request.data.get('cell')
    whatsapp            = request.data.get('whatsapp')
    website             = request.data.get('website')
    social_media        = request.data.get('social_media', {})
    present_address     = request.data.get('present_address')
    permanent_address   = request.data.get('permanent_address')
    blood_group         = request.data.get('blood_group')
    facebook            = request.data.get('facebook' or "")
    linkedin            = request.data.get('linkedin' or "")
    instagram           = request.data.get('instagram' or "")
    twitter             = request.data.get('twitter' or "")
    telegram            = request.data.get('telegram' or "")

    if cell:
        # Check if the cell number is already used by another user
        if PersonalDetails.objects.filter(cell=cell).exclude(user=target_user).exists():
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "The cell number is already used by another user."
            }, status=status.HTTP_400_BAD_REQUEST)

    blood_group_map = {
        'A+': 0, 'A-': 1, 'B+': 2, 'B-': 3,
        'AB+': 4, 'AB-': 5, 'O+': 6, 'O-': 7
    }
    blood_group_str = request.data.get('blood_group')
    blood_group = blood_group_map.get(blood_group_str)

    if blood_group is None and blood_group_str is not None:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid blood group provided."
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Prepare data for dynamic validation
    validation_data = {
        'full_name': full_name,
        'date_of_birth': date_of_birth,
        'cell': cell,
        'whatsapp': whatsapp,
        'website': website,
        'present_address': present_address,
        'permanent_address': permanent_address,
        'blood_group': blood_group,
        'facebook': facebook,
        'linkedin': linkedin,
        'instagram': instagram,
        'twitter': twitter,
        'telegram': telegram
    }
    
    # Filter out None and empty string values to avoid validation errors on optional fields
    validation_data = {k: v for k, v in validation_data.items() if v not in [None, '']}
    
    # Dynamic validation
    is_valid, errors = DynamicValidationService.validate_model_data(
        'PersonalDetails', 
        validation_data, 
        exclude_fields=['user']  # User validation handled separately
    )
    
    if not is_valid:
        return DynamicValidationService.create_error_response(
            errors, 
            "Please check the required fields and try again."
        )

    try:
        converted_date_of_birth = datetime.strptime(date_of_birth, "%d-%m-%Y").strftime("%Y-%m-%d")
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid date format. Date of birth must be in DD-MM-YYYY format."
        }, status=status.HTTP_400_BAD_REQUEST)

    if social_media and not isinstance(social_media, dict):
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid data type for social_media. It must be a JSON object or empty."
        }, status=status.HTTP_400_BAD_REQUEST)
    old_data = get_personal_old_data(target_user.id)
    # Transaction to create or update PersonalDetails
    try:
        with transaction.atomic():
            personal_details, created = PersonalDetails.objects.get_or_create(
                user=target_user,
                defaults={
                    "full_name"     : full_name,
                    "date_of_birth" : converted_date_of_birth,
                    "cell"          : cell,
                    "whatsapp"      : whatsapp,
                    "website"       : website,
                    "social_media"  : social_media,
                    "present_address": present_address,
                    "permanent_address": permanent_address,
                    "blood_group"   : blood_group,
                    "facebook"      : facebook,
                    "linkedin"      : linkedin,
                    "instagram"     : instagram,
                    "twitter"       : twitter,
                    "telegram"      : telegram,
                }
            )

            if not created:
                # Update the existing PersonalDetails
                personal_details.full_name      = full_name
                personal_details.date_of_birth  = converted_date_of_birth
                personal_details.cell           = cell
                personal_details.whatsapp       = whatsapp
                personal_details.website        = website
                personal_details.social_media   = social_media or {}
                personal_details.present_address = present_address
                personal_details.permanent_address = permanent_address
                personal_details.blood_group    = blood_group
                personal_details.updated_at     = now()
                personal_details.facebook      = facebook
                personal_details.linkedin      = linkedin
                personal_details.instagram     = instagram
                personal_details.twitter       = twitter
                personal_details.telegram      = telegram
                personal_details.save()
                
                # profile_completion, created = ProfileCompletion.objects.get_or_create(user=target_user)
                # profile_completion.calculate_completion_percentage()
                
                log_personal_details_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='update',
                    instance_before=old_data,
                    instance_after=personal_details
                )
            
                return Response({
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "PersonalDetails updated successfully.",
                    "id"            : personal_details.id
                }, status=status.HTTP_200_OK)

            log_personal_details_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='create',
                    instance_before=old_data,
                    instance_after=personal_details
                )
            
            # profile_completion, created = ProfileCompletion.objects.get_or_create(user=target_user)
            # profile_completion.calculate_completion_percentage()
            
            # if target_user.profile_status != 1:  # Assuming '1' indicates a complete profile
            #     if is_profile_complete(target_user):
            #         target_user.profile_status = 1  # Mark as complete
            #         target_user.save(update_fields=['profile_status'])

            return Response({
                "status"        : "success",
                "status_code"   : status.HTTP_201_CREATED,
                "message"       : "PersonalDetails created successfully.",
                "id"            : personal_details.id
            }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_self_personal_details(request):
#     """
#     API endpoint to retrieve the PersonalDetails of the logged-in user or a specified user by user_id.
#     """
#     try:
#         # Get user_id from request parameters (if provided)
#         user_id = request.query_params.get('user_id', None)

#         if user_id:
#             # Attempt to retrieve the user by ID
#             try:
#                 user = User.objects.get(id=user_id)
#             except User.DoesNotExist:
#                 return Response(
#                     {
#                         "status"        : "failed",
#                         "status_code"   : status.HTTP_404_NOT_FOUND,
#                         "message"       : f"User with id {user_id} does not exist."
#                     },
#                     status=status.HTTP_404_NOT_FOUND
#                 )
#         else:

#             user = request.user

#         # Fetch the PersonalDetails for the specified user
#         personal_details = PersonalDetails.objects.filter(user=user).first()

#         if not personal_details:
#             return Response(
#                 {
#                     "status"        : "failed",
#                     "status_code"   : status.HTTP_404_NOT_FOUND,
#                     "message"       : "No personal details found for the user."
#                 },
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         def get_blood_group_label(blood_group):
#             blood_group_choices = dict(PersonalDetails.blood_group_choices)
#             return blood_group_choices.get(blood_group, "")

#         # Serialize the personal details and ensure no `None` values
#         personal_details_data = {
#             "id"                : personal_details.id or "",
#             "full_name"         : personal_details.full_name or "",
#             "date_of_birth"     : personal_details.date_of_birth.strftime("%d-%m-%Y") if personal_details.date_of_birth else "",
#             "cell"              : str(personal_details.cell) if personal_details.cell else "",
#             "whatsapp"          : str(personal_details.whatsapp) if personal_details.whatsapp else "",
#             "website"           : personal_details.website or "",
#             "social_media"      : personal_details.social_media or {},
#             "present_address"   : personal_details.present_address or "",
#             "permanent_address" : personal_details.permanent_address or "",
#             "email"             : user.email or "",
#             "blood_group"       : get_blood_group_label(personal_details.blood_group)  or "" , # Convert to label,
#             "facebook"          : personal_details.facebook or "",
#             "linkedin"          : personal_details.linkedin or "",
#             "instagram"         : personal_details.instagram or "",
#             "twitter"           : personal_details.twitter or "",
#             "telegram"          : personal_details.telegram or ""
#         }

#         return Response(
#             {
#                 "status"        : "success",
#                 "status_code"   : status.HTTP_200_OK,
#                 "data"          : personal_details_data
#             },
#             status=status.HTTP_200_OK
#         )

#     except Exception as e:
#         return Response(
#             {
#                 "status"        : "failed",
#                 "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 "message"       : f"An error occurred: {str(e)}"
#             },
#             status=status.HTTP_500_INTERNAL_SERVER_ERROR
#         )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_self_personal_details(request):
    """
    API endpoint to retrieve the PersonalDetails of the logged-in user or a specified user by user_id.
    """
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
                        "status": "failed",
                        "status_code": status.HTTP_404_NOT_FOUND,
                        "message": f"User with id {user_id} does not exist."
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            user = request.user

        # Fetch the PersonalDetails for the specified user
        personal_details = PersonalDetails.objects.filter(user=user).first()

        def get_blood_group_label(blood_group):
            blood_group_choices = dict(PersonalDetails.blood_group_choices)
            return blood_group_choices.get(blood_group, "")

        # Serialize the personal details and ensure keys are present with empty values if data is missing
        personal_details_data = {
            "id": personal_details.id if personal_details else "",
            "full_name": personal_details.full_name or "" if personal_details else "",
            "date_of_birth": personal_details.date_of_birth.strftime("%d-%m-%Y") if personal_details and personal_details.date_of_birth else "",
            "cell": str(personal_details.cell) if personal_details and personal_details.cell else "",
            "whatsapp": str(personal_details.whatsapp) if personal_details and personal_details.whatsapp else "",
            "website": personal_details.website or "" if personal_details else "",
            "social_media": personal_details.social_media or {} if personal_details else {},
            "present_address": personal_details.present_address or "" if personal_details else "",
            "permanent_address": personal_details.permanent_address or "" if personal_details else "",
            "email": user.email or "",
            "blood_group": get_blood_group_label(personal_details.blood_group) if personal_details else "",
            "facebook": personal_details.facebook or "" if personal_details else "",
            "linkedin": personal_details.linkedin or "" if personal_details else "",
            "instagram": personal_details.instagram or "" if personal_details else "",
            "twitter": personal_details.twitter or "" if personal_details else "",
            "telegram": personal_details.telegram or "" if personal_details else ""
        }

        return Response(
            {
                "status": "success",
                "status_code": status.HTTP_200_OK,
                "data": personal_details_data
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {
                "status": "failed",
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "message": f"An error occurred: {str(e)}"
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

        

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_social_media_entry(request):
    """
    API endpoint to delete a specific social media entry based on a key and optional user_id provided via request data.
    If user_id is provided, the request.user must be a Super Admin or Master Admin to delete the social media entry for that user.
    If no user_id is provided, it attempts to delete the social media entry of the logged-in user.
    """
    social_media_key = request.data.get('social_media_key')
    user_id = request.data.get('user_id')

    if not social_media_key:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Social media key is required."
        }, status=status.HTTP_400_BAD_REQUEST)

    try:

        if user_id:
            
            if request.user.id == user_id:
                target_user = request.user
                
            else:
            # Ensure the requester has permission to delete another user's record
                if not request.user.roles.filter(role__name__in=["Master Admin", "Super Admin"]).exists():
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_403_FORBIDDEN,
                        "message"       : "You do not have permission to perform this action."
                    }, status=status.HTTP_403_FORBIDDEN)

                target_user = User.objects.filter(pk=user_id).first()
                if not target_user:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "User not found."
                    }, status=status.HTTP_404_NOT_FOUND)

                # Check role permissions
                if request.user.roles.filter(role__name="Master Admin").exists():
                    if target_user.roles.filter(role__name="Master Admin").exists():
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_403_FORBIDDEN,
                            "message"       : "Admins cannot edit other Admins."
                        }, status=status.HTTP_403_FORBIDDEN)

                    if not target_user.roles.filter(role__name__in=["Batch Admin", "General User"]).exists():
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_403_FORBIDDEN,
                            "message"       : "Admins can only edit Batch Admin and General Users."
                        }, status=status.HTTP_403_FORBIDDEN)

                    if target_user.lock_profile:
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_403_FORBIDDEN,
                            "message"       : "The profile is locked. Only Super Admin can edit this user."
                        }, status=status.HTTP_403_FORBIDDEN)

                personal_details = PersonalDetails.objects.get(user=target_user)
                
                if not personal_details:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "PersonalDetails record not found."
                    }, status=status.HTTP_404_NOT_FOUND)
                
        else:
            # Handle deletion for the logged-in user
            personal_details = PersonalDetails.objects.get(user=target_user)
            
            if not personal_details:
                return Response({
                    "status"        : "failed",
                    "status_code"   : status.HTTP_404_NOT_FOUND,
                    "message"       : "PersonalDetails record not found."
                }, status=status.HTTP_404_NOT_FOUND)

        # Check if the key exists in the social_media dictionary
        if social_media_key in personal_details.social_media:
            # Delete the entry from the dictionary
            del personal_details.social_media[social_media_key]
            personal_details.save()
            

            return Response({
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Social media entry deleted successfully."
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_404_NOT_FOUND,
                "message"       : "Social media key not found."
            }, status=status.HTTP_404_NOT_FOUND)

    except User.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "User not found."
        }, status=status.HTTP_404_NOT_FOUND)

    except PersonalDetails.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "Personal details not found."
        }, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)