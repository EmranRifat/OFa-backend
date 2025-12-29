
from rest_framework.decorators  import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response    import Response
from rest_framework             import status

from fcc_app.views.check_user import validate_user_update_permissions
from ..models                   import Education
from django.utils.timezone      import now
from django.core.exceptions     import PermissionDenied
from users.models               import User
from audit_logs.services.education_log_service import log_education_change, get_education_old_data
from ..services.validation_service import DynamicValidationService

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_educations(request):
    
    """
    API endpoint to create or update one or multiple Education records.
    """
    educations_data = request.data.get('educations')
    user_id         = request.data.get('user_id')
    
    try:
        if user_id:
            user_id = int(user_id)
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not user_id:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "User ID is required."
        }, status=status.HTTP_400_BAD_REQUEST)
    
    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    if not educations_data:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "The 'educations' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not isinstance(educations_data, list):
        educations_data = [educations_data]

    try:
        response_data = []
        
        institution_type_mapping = {
            "school": 0,
            "high_school": 1,
            "undergrad": 2,
            "master": 3,
            "phd": 4,
            "others": 6,
            "bachelor": 5,  # Assuming 'college' is treated as 'others'
        }
        for i, education_data in enumerate(educations_data):
            education_id  = education_data.get('id')
            college_name  = education_data.get('college_name')
            qualification = education_data.get('qualification')
            subject       = education_data.get('subject')
            passing_year  = education_data.get('passing_year')
            current       = education_data.get('current', False)
            grade         = education_data.get('grade' , "")
            description   = education_data.get('description' , "")
            institution_type_key = education_data.get('institution_type', "").lower()

            # Prepare data for dynamic validation
            validation_data = {
                'college_name': college_name,
                'qualification': qualification,
                'subject': subject,
                'passing_year': passing_year,
                'current': current,
                'grade': grade,
                'description': description,
                'institution_type': institution_type_mapping.get(institution_type_key, 5)
            }
            
            # Dynamic validation for Education
            is_valid, errors = DynamicValidationService.validate_model_data(
                'Education', 
                validation_data, 
                exclude_fields=['user']  # User validation handled separately
            )
            
            if not is_valid:
                return DynamicValidationService.create_error_response(
                    errors, 
                    f"Validation failed for education entry {i+1}. Please check the required fields."
                )

            if institution_type_key not in institution_type_mapping:
                return Response({
                    "status": "failed",
                    "status_code": status.HTTP_400_BAD_REQUEST,
                    "message": f"Invalid 'institution_type' provided: '{institution_type_key}'. Must be one of {list(institution_type_mapping.keys())}."
                }, status=status.HTTP_400_BAD_REQUEST)
            
            institution_type = institution_type_mapping.get(institution_type_key, 6)
            
            if education_id:
                education = Education.objects.filter(id=education_id, user=target_user).first()
                if not education:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : f"Education with id {education_id} not found for the current user."
                    }, status=status.HTTP_404_NOT_FOUND)

                education_before = get_education_old_data(education.id)
                
                education.college_name  = college_name
                education.qualification = qualification
                education.subject       = subject
                education.passing_year  = passing_year
                education.current       = current
                education.grade         = grade
                education.description   = description
                education.institution_type = institution_type
                
                education.save()
                
                education_after = get_education_old_data(education.id)
                
                log_education_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='update',
                    instance_before=education_before,
                    instance_after=education_after
                )
                
                response_data.append({"id": education.id, "message": "Education updated successfully."})
                
                # change_description = f"Updated Education {education_id} for user {target_user.id}."
                
            else:
                education = Education.objects.create(
                    user            = target_user,
                    college_name    = college_name,
                    qualification   = qualification,
                    subject         = subject,
                    passing_year    = passing_year,
                    current         = current,
                    grade           = grade,
                    institution_type = institution_type,
                    description     = description
                )
                
                log_education_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='create',
                    instance_after=education
                )
                                
                response_data.append({
                    "id"        : education.id, 
                    "message"   : "Education created successfully."
                    })
                # change_description = f"Created new Education for user {target_user.id}."

        # if target_user.profile_status != 1:  # Assuming '1' indicates a complete profile
        #         if is_profile_complete(target_user):
        #             target_user.profile_status = 1  # Mark as complete
        #             target_user.save(update_fields=['profile_status'])
        
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "Education(s) processed successfully.",
            "data"          : response_data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_self_educations(request):
    """
    API endpoint to retrieve all education records for the logged-in user or a specified user by user_id.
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

        # Fetch all education records for the specified user
        # educations = Education.objects.filter(user=user)
        educations = Education.objects.filter(user=user, is_deleted=False)

        # Serialize the education records
        education_list = []
        for education in educations:
            education_list.append({
                "id"            : education.id,
                "institution_type": education.get_institution_type_display() or "",
                "college_name"  : education.college_name or "",
                "qualification" : education.qualification or "",
                "subject"       : education.subject or "",
                "passing_year"  : education.passing_year or "",
                "current"       : education.current,
                "grade"         : education.grade or "",
                "description"   : education.description or ""
            })

        if not education_list:
            education_list.append({
                "id"            : "",
                "college_name"  : "",
                "institution_type" : "",
                "qualification" : "",
                "subject"       : "",
                "passing_year"  : "",
                "current"       : "",
                "grade"         : "",
                "description"   : ""
            })

        return Response(
            {
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Education records retrieved successfully.",
                "data"          : education_list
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
def delete_education(request):
    """
    API endpoint to soft delete an education record based on education_id and optional user_id provided via request data.
    Soft deletion marks the record as deleted (is_deleted=True) instead of removing it from the database.
    If user_id is provided, the request.user must be a Super Admin or Master Admin to delete the education record for that user.
    If no user_id is provided, it attempts to delete the education record of the logged-in user by education_id.
    """
    education_id    = request.data.get('education_id')
    user_id         = request.data.get('user_id')

    if not education_id:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Education ID is required."
        }, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        
        if user_id:
            if user_id and int(user_id) == request.user.id:
                target_user = request.user
                # education = Education.objects.get(id=education_id, user=target_user)
                
                # if not education:
                #     return Response({
                #         "status"        : "failed",
                #         "status_code"   : status.HTTP_404_NOT_FOUND,
                #         "message"       : "Education record not found."
                #     }, status=status.HTTP_404_NOT_FOUND)
                
                try:
                    education = Education.objects.get(id=education_id)
                except Education.DoesNotExist:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "Education record not found."
                    }, status=status.HTTP_404_NOT_FOUND)

                # Check if the education record belongs to the target user
                if education.user != target_user:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_403_FORBIDDEN,
                        "message"       : "The education record does not belong to the specified target user."
                    }, status=status.HTTP_403_FORBIDDEN)

                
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

                # education = Education.objects.get(id=education_id, user=target_user)
                
                # if not education:
                #     return Response({
                #         "status"        : "failed",
                #         "status_code"   : status.HTTP_404_NOT_FOUND,
                #         "message"       : "Education record not found."
                #     }, status=status.HTTP_404_NOT_FOUND)
                try:
                    education = Education.objects.get(id=education_id)
                except Education.DoesNotExist:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "Education record not found."
                    }, status=status.HTTP_404_NOT_FOUND)

                # Check if the education record belongs to the target user
                if education.user != target_user:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_403_FORBIDDEN,
                        "message"       : "The education record does not belong to the specified target user."
                    }, status=status.HTTP_403_FORBIDDEN)

            
        else:
            # Handle deletion for the logged-in user
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "User ID is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Soft delete the found education record
        education.is_deleted = True
        education.deleted_by = request.user
        education.deleted_at = now()
        education.save()
        
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "Education record deleted successfully."
        }, status=status.HTTP_200_OK)

    except Education.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "Education record not found."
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