from datetime import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from audit_logs.services.next_gen_log_service import get_nextgen_old_data, log_nextgen_change
from fcc_app.models import NextGenDetails, ProfessionSubType, ProfessionType
from fcc_app.views.check_user import validate_user_update_permissions
from users.models import User
from django.utils.timezone import now
from ..services.validation_service import DynamicValidationService


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_nextgen_details(request):
    user_id = request.data.get('user_id')
    nextgen_data = request.data.get('nextgen_details')

    if not user_id:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "The 'user_id' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not nextgen_data:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "The 'nextgen_details' field must be provided."
        }, status=status.HTTP_400_BAD_REQUEST)

    if not isinstance(nextgen_data, list):
        nextgen_data = [nextgen_data]

    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    # Pre-defined mappings
    sex_mapping = {v: k for k, v in NextGenDetails.gen_sex_choices}
    blood_group_mapping = {v: k for k, v in NextGenDetails.blood_group_choices}
    relationship_mapping = {v: k for k, v in NextGenDetails.relationship_choices}

    response_data = []

    try:
        for detail_data in nextgen_data:
            detail_id = detail_data.get('id')
            name = detail_data.get('name')
            sex = sex_mapping.get(detail_data.get('sex'), None)
            dob = detail_data.get('dob', None)
            blood_group = blood_group_mapping.get(detail_data.get('blood_group'), None)
            relationship = relationship_mapping.get(detail_data.get('relationship'), None)
            profession_type_id = detail_data.get('profession_type_id') or None
            profession_subtype_id = detail_data.get('profession_subtype_id') or None
            custom_profession_type = detail_data.get('custom_profession_type', None)
            custom_profession_subtype = detail_data.get('custom_profession_subtype', None)
            location = detail_data.get('location', None)

            # Prepare data for dynamic validation
            validation_data = {
                'name': name,
                'dob': dob,
                'sex': sex,
                'relationship': relationship,
                'blood_group': blood_group,
                'profession_type': profession_type_id,
                'profession_subtype': profession_subtype_id,
                'custom_profession_type': custom_profession_type,
                'custom_profession_subtype': custom_profession_subtype,
                'location': location
            }
            
            # Dynamic validation for NextGenDetails
            is_valid, errors = DynamicValidationService.validate_model_data(
                'NextGenDetails', 
                validation_data, 
                exclude_fields=['user']  # User validation handled separately
            )
            
            if not is_valid:
                return DynamicValidationService.create_error_response(
                    errors, 
                    f"Validation failed for next generation entry {i+1}. Please check the required fields."
                )

            # Initialize these to None to prevent undefined variable errors
            profession_type = None
            profession_subtype = None

            if profession_type_id:
                try:
                    profession_type = ProfessionType.objects.get(id=profession_type_id)
                except ProfessionType.DoesNotExist:
                    return Response({
                        "status": "failed",
                        "status_code": status.HTTP_400_BAD_REQUEST,
                        "message": f"Invalid 'profession_type_id': {profession_type_id}."
                    }, status=status.HTTP_400_BAD_REQUEST)

            if profession_subtype_id:
                try:
                    profession_subtype = ProfessionSubType.objects.get(id=profession_subtype_id)
                except ProfessionSubType.DoesNotExist:
                    return Response({
                        "status": "failed",
                        "status_code": status.HTTP_400_BAD_REQUEST,
                        "message": f"Invalid 'profession_subtype_id': {profession_subtype_id}."
                    }, status=status.HTTP_400_BAD_REQUEST)

            defaults = {
                'name': name,
                'sex': sex,
                'dob': dob,
                'blood_group': blood_group,
                'relationship': relationship,
                'profession_type': profession_type,
                'profession_subtype': profession_subtype,
                'location': location,
                'custom_profession_type': custom_profession_type,
                'custom_profession_subtype': custom_profession_subtype
            }

            instance_before = get_nextgen_old_data(detail_id) if detail_id else None

            if detail_id:
                detail, created = NextGenDetails.objects.update_or_create(
                    id=detail_id,
                    user=target_user,
                    defaults=defaults
                )
                message = "NextGenDetail updated successfully." if not created else "NextGenDetail created with new ID."
            else:
                detail = NextGenDetails.objects.create(user=target_user, **defaults)
                message = "NextGenDetail created successfully."

            log_nextgen_change(
                performed_by=request.user,
                target_user=target_user,
                operation='create' if not detail_id else 'update',
                instance_before=instance_before,
                instance_after=detail
            )

            response_data.append({"id": detail.id, "message": message})

        return Response({
            "status": "success",
            "status_code": status.HTTP_200_OK,
            "message": "NextGenDetail(s) processed successfully.",
            "data": response_data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_self_nextgen_details(request):
    """
    API endpoint to retrieve all NextGenDetails records for the logged-in user.
    """
    
    user_id = request.query_params.get('user_id')
    
    
    try:
        if user_id:
            user_id = int(user_id)
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    if user_id:
        target_user = User.objects.get(pk=user_id)
        
        if not target_user:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_404_NOT_FOUND,
                "message"       : "User not found."
            }, status=status.HTTP_404_NOT_FOUND)
    else:
        target_user = request.user
    
    try:
        # Fetch all NextGenDetails for the logged-in user
        nextgen_details = NextGenDetails.objects.filter(user=target_user , is_deleted=False)

        # Map enums back to readable strings
        sex_mapping = {k: v for k, v in NextGenDetails.gen_sex_choices}
        blood_group_mapping = {k: v for k, v in NextGenDetails.blood_group_choices}

        # Serialize the details
        details_list = []
        for detail in nextgen_details:
            details_list.append({
                "id"            : detail.id,
                "name"          : detail.name or "",
                "sex"           : sex_mapping.get(detail.sex, ""),
                "dob"           : detail.dob.strftime("%d-%m-%Y") if detail.dob else "",
                "blood_group"   : blood_group_mapping.get(detail.blood_group, ""),
                "relationship"  : "Grandchildren" if detail.relationship == 1 else "Children",
                "profession_type"    : detail.profession_type.name if detail.profession_type else "",
                "profession_type_id" : detail.profession_type.id if detail.profession_type else "",
                "profession_subtype" : detail.profession_subtype.name if detail.profession_subtype else "",
                "profession_subtype_id": detail.profession_subtype.id if detail.profession_subtype else "",
                "location"     : detail.location or "",
                "custom_profession_type": detail.custom_profession_type or "",
                "custom_profession_subtype": detail.custom_profession_subtype or "",
            })

        if not details_list:
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "No NextGenDetails records found.",
                    "data"          : []
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "NextGenDetails records retrieved successfully.",
                "data"          : details_list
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
def delete_next_gen(request):
    """
    API endpoint to soft delete a NextGenDetails record based on next_gen_id and optional user_id.
    """
    next_gen_id = request.data.get('next_gen_id')
    user_id = request.data.get('user_id')
    #("next_gen_id:", next_gen_id)
    if not next_gen_id:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "NextGen ID is required."
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        if user_id:
            
            if request.user.id == user_id:
                target_user = request.user

                next_gen_details = NextGenDetails.objects.get(id=next_gen_id, user=target_user)
                
                if not next_gen_details:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "NextGenDetails record not found."
                    }, status=status.HTTP_404_NOT_FOUND)
                
            else:
                #("welcome to else")
                target_user = User.objects.filter(pk=user_id).first()
                if not target_user:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "User not found."
                    }, status=status.HTTP_404_NOT_FOUND)
                #("calling function")
                is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
                if not is_allowed:
                    return error_response

                next_gen_details = NextGenDetails.objects.get(id=next_gen_id, user=target_user)
                
                if not next_gen_details:
                    return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_404_NOT_FOUND,
                        "message"       : "NextGenDetails record not found."
                    }, status=status.HTTP_404_NOT_FOUND)
            
        else:
            # Handle deletion for the logged-in user
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "User ID is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Perform soft delete
        next_gen_details.is_deleted = True
        next_gen_details.deleted_by = request.user
        next_gen_details.deleted_at = now()
        next_gen_details.save()
        
        # try:
        #     profile_completion = ProfileCompletion.objects.get(user=target_user)
        #     profile_completion.calculate_completion_percentage()
        # except ProfileCompletion.DoesNotExist:
        #     pass  # Handle users without a profile completion record if needed

        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "message"       : "NextGenDetails record deleted successfully."
        }, status=status.HTTP_200_OK)

    except NextGenDetails.DoesNotExist:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_404_NOT_FOUND,
            "message"       : "NextGenDetails record not found."
        }, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)