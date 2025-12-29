from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from fcc_app.models import Achievement, Education, Images, NextGenDetails, Profession
from django.db import transaction
from fcc_app.views.check_user import validate_user_update_permissions
from users.models import User
from audit_logs.services.audit_log.images.file_logger import save_image_audit_copy


# def is_profile_complete(user):
#     has_fcc_details = hasattr(user, 'fcc_details')
#     # #(f"FCC Details: {has_fcc_details}")

#     has_personal_details = hasattr(user, 'personaldetails')
#     # #(f"Personal Details: {has_personal_details}")

#     has_education = Education.objects.filter(user=user).exists()
#     # #(f"Education Exists: {has_education}")

#     has_profession = Profession.objects.filter(user=user).exists()
#     # #(f"Profession Exists: {has_profession}")

#     has_achievement = Achievement.objects.filter(user=user).exists()
#     # #(f"Achievement Exists: {has_achievement}")

#     has_marital_details = hasattr(user, 'maritaldetails')
#     # #(f"Marital Details: {has_marital_details}")

#     has_next_gen_details = NextGenDetails.objects.filter(user=user).exists()
#     # #(f"NextGen Details: {has_next_gen_details}")

#     return all([
#         has_fcc_details,
#         has_personal_details,
#         has_education,
#         has_profession,
#         has_achievement,
#         has_marital_details,
#         has_next_gen_details
#     ])

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_images(request):
    
    try:
        # Check for user_id to determine target user
        user_id = request.data.get('user_id')
        # target_user = request.user

        if not user_id:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "Missing required parameter: 'user_id'."
            }, status=status.HTTP_400_BAD_REQUEST)
        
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
    
        # Get images from request
        portrait_image  = request.FILES.get('portrait_image')
        family_image    = request.FILES.get('family_image')

        # Check if at least one image is provided
        if not portrait_image and not family_image:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "At least one image ('portrait_image' or 'family_image') must be provided."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Retrieve or create an Images object for the target user
        with transaction.atomic():
            existing_image_obj = Images.objects.filter(user=target_user).first()
            
            
            # 💾 Audit logging before DB save
            if portrait_image:
                save_image_audit_copy(
                    user_email=target_user.email,
                    image_field=portrait_image,
                    image_type='portrait_images',
                    operation='upload',
                    performed_by_user=request.user,
                    target_user=target_user
                )
            if family_image:
                save_image_audit_copy(
                    user_email=target_user.email,
                    image_field=portrait_image,
                    image_type='family_images',
                    operation='upload',
                    performed_by_user=request.user,
                    target_user=target_user
                )
            # Update or create the Images entry
            image_obj, created = Images.objects.update_or_create(
                user=target_user,
                defaults={
                    'portrait_image': portrait_image or (existing_image_obj.portrait_image if existing_image_obj else None),
                    'family_image': family_image or (existing_image_obj.family_image if existing_image_obj else None),
                }
            )

            # Build absolute URLs for the images
            portrait_image_url = (
                request.build_absolute_uri(image_obj.portrait_image.url) if image_obj.portrait_image else None
            )
            family_image_url = (
                request.build_absolute_uri(image_obj.family_image.url) if image_obj.family_image else None
            )

            # Check and update profile status if it is incomplete
            if target_user.profile_status != 1:  # Assuming '1' indicates a complete profile
                    target_user.profile_status = 1  # Mark as complete
                    target_user.save(update_fields=['profile_status'])

        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "Images uploaded successfully.",
            "data": {
                "id": image_obj.id,
                "portrait_image_url": portrait_image_url,
                "family_image_url": family_image_url,
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_uploaded_images(request):
    """
    API to fetch portrait and family images for the logged-in user or a specified user by user_id.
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
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : f"User with id {user_id} does not exist."
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            # Default to the logged-in user if user_id is not provided
            user = request.user

        # Fetch the Images record for the specified user
        image_obj = Images.objects.filter(user=user).first()

        if not image_obj:
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "No Images Found!.",
                    "data": {
                        "id": "",
                        "portrait_image_url": "",
                        "family_image_url": "",
                    }
            },
            status=status.HTTP_200_OK
            )

        # Build absolute URLs for the images
        portrait_image_url = request.build_absolute_uri(image_obj.portrait_image.url) if image_obj.portrait_image else ""
        family_image_url = request.build_absolute_uri(image_obj.family_image.url) if image_obj.family_image else ""

        return Response(
            {
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Images retrieved successfully.",
                "data": {
                    "id": image_obj.id,
                    "portrait_image_url": portrait_image_url,
                    "family_image_url": family_image_url,
                }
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
def delete_images(request):
    
    try:
        user_id         = request.data.get('user_id')
        delete_portrait = request.data.get('delete_portrait') == 'true'
        delete_family   = request.data.get('delete_family') == 'true'

        if not delete_portrait and not delete_family:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "No deletion action specified. Set 'delete_portrait' or 'delete_family' to 'true'."
            }, status=status.HTTP_400_BAD_REQUEST)
        
    # Check if user is updating their own data
        if user_id and int(user_id) == request.user.id:
            # User is updating their own data, no further checks needed
            target_user = request.user
        elif user_id and int(user_id) != request.user.id:
            # User is updating someone else's data
            if not request.user.roles.filter(role__name__in=["Master Admin", "Super Admin"]).exists():
                # If user is not Master Admin or Super Admin, deny access
                return Response({
                    "status"        : "failed",
                    "status_code"   : status.HTTP_403_FORBIDDEN,
                    "message"       : "You do not have permission to perform this action."
                }, status=status.HTTP_403_FORBIDDEN)

            try:
                target_user = User.objects.get(pk=user_id)

                # Super Admin can edit anyone
                if request.user.roles.filter(role__name="Super Admin").exists():
                    # No restrictions for Super Admin
                    pass
                elif request.user.roles.filter(role__name="Master Admin").exists():
                    # Master Admin cannot edit other Admins
                    if target_user.roles.filter(role__name="Master Admin").exists():
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_403_FORBIDDEN,
                            "message"       : "Admins cannot edit other Admins."
                        }, status=status.HTTP_403_FORBIDDEN)
                    
                    # Master Admin can only edit Batch Admin and General Users
                    if not target_user.roles.filter(role__name__in=["Batch Admin", "General User"]).exists():
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_403_FORBIDDEN,
                            "message"       : "Admins can only edit Batch Admin and General Users."
                        }, status=status.HTTP_403_FORBIDDEN)
                else:
                    # Users without Master Admin or Super Admin role cannot edit others' data
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_403_FORBIDDEN,
                        "message"       : "You do not have permission to perform this action."
                    }, status=status.HTTP_403_FORBIDDEN)

                # If the target user's profile is locked and user is not Super Admin
                if target_user.lock_profile and not request.user.roles.filter(role__name="Super Admin").exists():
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

        image_obj = Images.objects.get(user=target_user)

        with transaction.atomic():
            portrait_deleted = False
            family_deleted = False

            if delete_portrait:
                
                save_image_audit_copy(
                    user_email=target_user.email,
                    image_field=image_obj.portrait_image,
                    image_type='portrait_images',
                    operation='delete',
                    performed_by_user=request.user,
                    target_user=target_user
                )
                
                if image_obj.portrait_image:
                    image_obj.portrait_image.delete()
                    image_obj.portrait_image = None
                    portrait_deleted = True
                else:
                    portrait_deleted = None  # Indicate no image to delete

            if delete_family:
                
                save_image_audit_copy(
                        user_email=target_user.email,
                        image_field=image_obj.portrait_image,
                        image_type='family_images',
                        operation='delete',
                        performed_by_user=request.user,
                        target_user=target_user
                    )
                
                if image_obj.family_image:
                    image_obj.family_image.delete()
                    image_obj.family_image = None
                    family_deleted = True
                else:
                    family_deleted = None  # Indicate no image to delete

            image_obj.save()

        response_message = {
            "portrait_status"   : "deleted" if portrait_deleted else "no image to delete" if portrait_deleted is None else "not requested",
            "family_status"     : "deleted" if family_deleted else "no image to delete" if family_deleted is None else "not requested"
        }

        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : response_message
        }, status=status.HTTP_200_OK)

    except Images.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "No images found for the specified user."
        }, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)