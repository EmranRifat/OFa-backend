from django.shortcuts           import get_object_or_404
from rest_framework.decorators  import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response    import Response
from rest_framework             import status
from django.utils.timezone      import now
from audit_logs.services.marital_log_service import get_marital_old_data, log_marital_change
from fcc_app.models             import MaritalDetails, ProfessionSubType, ProfessionType
from datetime                   import datetime
from django.db                  import transaction
from fcc_app.views.check_user import validate_user_update_permissions
from users.models               import User
from ..services.validation_service import DynamicValidationService


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def marital_choices(request):
    """
    API endpoint to get the choices for MaritalDetails.
    """
    marital_status_choices = [
        {"id": 0, "name": "Single"},
        {"id": 1, "name": "Married"},
        {"id": 2, "name": "Divorced"},
        {"id": 3, "name": "Widowed"},
        {"id": 4, "name": "Undisclosed"}
    ]

    return Response(
        {
            "status"      : "success",
            "status_code" : status.HTTP_200_OK,
            "data"        : marital_status_choices,
        },
        status=status.HTTP_200_OK
    )



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_marital_details(request):
    """
    API endpoint to create or update MaritalDetails for the logged-in user or another user if 'user_id' is provided.
    Master Admin or Super Admin roles are required to update on behalf of another user.
    """
    user_id = request.data.get('user_id')
    marital_status = request.data.get("marital_status")
    spouse_dob = request.data.get("spouse_dob") or None
    date_of_marriage = request.data.get("date_of_marriage") or None
    profession_type_id = request.data.get("profession_type_id", None)
    profession_subtype_id = request.data.get("profession_subtype_id", None)
    location = request.data.get("location", None)
    custom_profession_type = request.data.get("custom_profession_type", "")
    custom_profession_subtype = request.data.get("custom_profession_subtype", "")

    if not user_id:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Missing input: 'user_id' is required."
        }, status=status.HTTP_400_BAD_REQUEST)

    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    try:
        user_id = int(user_id)
    except ValueError:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    marital_status_map = {
        "Single": 0,
        "Married": 1,
        "Divorced": 2,
        "Widowed": 3,
        "Undisclosed": 4
    }

    blood_group_map = {
        "A+": 0, "A-": 1, "B+": 2, "B-": 3,
        "AB+": 4, "AB-": 5, "O+": 6, "O-": 7
    }

    # Validate marital status
    marital_status_str = marital_status
    marital_status = marital_status_map.get(marital_status_str)
    if marital_status is None and marital_status_str:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": f"Invalid marital status '{marital_status_str}'. Valid options are: {list(marital_status_map.keys())}."
        }, status=status.HTTP_400_BAD_REQUEST)

    # Normalize and validate blood group
    raw_blood_group = request.data.get("spouse_blood_group") or None
    if raw_blood_group and raw_blood_group not in blood_group_map:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": f"Invalid spouse blood group '{raw_blood_group}'. Valid options are: {list(blood_group_map.keys())}."
        }, status=status.HTTP_400_BAD_REQUEST)
    spouse_blood_group = blood_group_map.get(raw_blood_group) if raw_blood_group else None
    
    # Normalize date inputs
    try:
        if spouse_dob:
            spouse_dob = datetime.strptime(spouse_dob, "%d-%m-%Y").date()
        if date_of_marriage:
            date_of_marriage = datetime.strptime(date_of_marriage, "%d-%m-%Y").date()
    except ValueError as e:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": f"Date format error: {str(e)}; expected format DD-MM-YYYY."
        }, status=status.HTTP_400_BAD_REQUEST)

    # Prevent spouse data for Single or Undisclosed
    if marital_status in [marital_status_map["Single"], marital_status_map["Undisclosed"]] and any(
        request.data.get(field) for field in ["spouse_name", "spouse_dob", "spouse_blood_group", "date_of_marriage"]
    ):
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "No spouse details should be provided when marital status is 'Single' or 'Undisclosed'."
        }, status=status.HTTP_400_BAD_REQUEST)

    profession_type = None
    if profession_type_id not in [None, "", "null"]:
        try:
            profession_type_id = int(profession_type_id)
            profession_type = get_object_or_404(ProfessionType, id=profession_type_id)
        except (ValueError, ProfessionType.DoesNotExist):
            return Response({
                "status": "failed",
                "status_code": status.HTTP_400_BAD_REQUEST,
                "message": "Invalid profession type ID."
            }, status=status.HTTP_400_BAD_REQUEST)

    profession_subtype = None
    if profession_subtype_id not in [None, "", "null"]:
        try:
            profession_subtype_id = int(profession_subtype_id)
            profession_subtype = get_object_or_404(ProfessionSubType, id=profession_subtype_id)
        except (ValueError, ProfessionSubType.DoesNotExist):
            return Response({
                "status": "failed",
                "status_code": status.HTTP_400_BAD_REQUEST,
                "message": "Invalid profession subtype ID."
            }, status=status.HTTP_400_BAD_REQUEST)
    
    # Perform DB save/update
    try:
        with transaction.atomic():
            instance_before = get_marital_old_data(user_id)

            marital_details, created = MaritalDetails.objects.update_or_create(
                user=target_user,
                defaults={
                    "marital_status": marital_status,
                    "spouse_name": request.data.get("spouse_name"),
                    "spouse_dob": spouse_dob,
                    "spouse_blood_group": spouse_blood_group,
                    "date_of_marriage": date_of_marriage,
                    "profession_type": profession_type,
                    "profession_subtype": profession_subtype,
                    "location": location,
                    "custom_profession_type": custom_profession_type,
                    "custom_profession_subtype": custom_profession_subtype
                }
            )

            log_marital_change(
                performed_by=request.user,
                target_user=target_user,
                operation='create' if created else 'update',
                instance_before=instance_before,
                instance_after=marital_details
            )

            return Response({
                "status": "success",
                "status_code": status.HTTP_201_CREATED if created else status.HTTP_200_OK,
                "message": "MaritalDetails created successfully." if created else "MaritalDetails updated successfully.",
                "id": marital_details.id
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)





@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_marital_details(request):
    """
    API endpoint to fetch MaritalDetails for the logged-in user or a specified user by user_id.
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

        # Fetch MaritalDetails for the specified user
        marital_details = MaritalDetails.objects.filter(user=user).first()

        if not marital_details:
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "No marital details found for the user.",
                    "data"          : {}
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Map enumeration values to readable strings
        marital_status_map = {
            0: "Single",
            1: "Married",
            2: "Divorced",
            3: "Widowed",
            4: "Undisclosed"
        }
        blood_group_map = {
            0: "A+",
            1: "A-",
            2: "B+",
            3: "B-",
            4: "AB+",
            5: "AB-",
            6: "O+",
            7: "O-"
        }

        # Serialize the MaritalDetails
        marital_details_data = {
            "id"                : marital_details.id,
            "marital_status"    : marital_status_map.get(marital_details.marital_status, ""),
            "spouse_name"       : marital_details.spouse_name or "",
            "spouse_dob"        : marital_details.spouse_dob.strftime("%d-%m-%Y") if marital_details.spouse_dob else "",
            "spouse_blood_group": blood_group_map.get(marital_details.spouse_blood_group, ""),
            "date_of_marriage"  : marital_details.date_of_marriage.strftime("%d-%m-%Y") if marital_details.date_of_marriage else "",
            "profession_type"    : marital_details.profession_type.name if marital_details.profession_type else "",
            "profession_type_id" : marital_details.profession_type.id if marital_details.profession_type else "",
            "profession_subtype" : marital_details.profession_subtype.name if marital_details.profession_subtype else "",
            "profession_subtype_id": marital_details.profession_subtype.id if marital_details.profession_subtype else "",
            "location"     : marital_details.location or "",
            "custom_profession_type": marital_details.custom_profession_type or "",
            "custom_profession_subtype": marital_details.custom_profession_subtype or ""
        }

        return Response(
            {
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Marital details retrieved successfully.",
                "data"          : marital_details_data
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
