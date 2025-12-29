import datetime
from rest_framework.decorators  import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response    import Response
from rest_framework             import status
from fcc_app.views.check_user   import validate_user_update_permissions
from users.models               import User
from ..models                   import FCCDetails
from django.utils.timezone      import now
from django.db                  import transaction
from datetime                   import datetime
from audit_logs.services.fcc_log_service import log_fcc_details_change , get_fcc_old_data # adjust if needed 
from ..services.validation_service import DynamicValidationService 

def validate_to_year(to_year, from_year, existing_to_year):
    if not to_year or to_year == existing_to_year:
        return None  # No change or nothing to validate

    try:
        to_year = int(to_year)
    except ValueError:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Invalid input: 'to_year' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    if to_year < from_year:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "To year cannot be less than the from year."
        }, status=status.HTTP_400_BAD_REQUEST)

    if to_year > from_year + 6:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": f"To year cannot be greater than {from_year + 6} year."
        }, status=status.HTTP_400_BAD_REQUEST)
        
        #  Old Code
        # if to_year:
                #     if to_year != fcc_details.to_year:
                    
                #         try:
                #             to_year = int(to_year)
                #             # #("sss", to_year)# Convert to_year to an integer
                #         except ValueError:
                #             return Response({
                #                 "status"        : "failed",
                #                 "status_code"   : status.HTTP_400_BAD_REQUEST,
                #                 "message"       : "Invalid input: 'to_year' must be a valid integer."
                #             }, status=status.HTTP_400_BAD_REQUEST)

                #         if to_year < fcc_details.from_year:
                #             # #(f"Debug: to_year={to_year}, from_year={fcc_details.from_year}")
                #             return Response({
                #                 "status"        : "failed",
                #                 "status_code"   : status.HTTP_400_BAD_REQUEST,
                #                 "message"       : "To year cannot be less than the from year."
                #             }, status=status.HTTP_400_BAD_REQUEST)
                            
                #         if to_year > fcc_details.from_year + 6:
                #             return Response({
                #                 "status"        : "failed",
                #                 "status_code"   : status.HTTP_400_BAD_REQUEST,
                #                 "message"       : f"To year cannot be greater than {fcc_details.from_year + 6} year."
                #             }, status=status.HTTP_400_BAD_REQUEST)
                

    return to_year  # Return valid value if no error

def update_batch_number(fcc_details, batch_number, user):
    if batch_number == fcc_details.batch_number:
        return None  # No changes needed

    # Check Super Admin permission
    if not user.roles.filter(role__name='Super Admin').exists():
        return Response({
            "status": "failed",
            "status_code": status.HTTP_403_FORBIDDEN,
            "message": "You do not have permission to perform this action. Only Super Admin can edit batch number."
        }, status=status.HTTP_403_FORBIDDEN)

    hardcoded_batches = {
        1: {"from_year": 1958, "to_year": 1960},
        2: {"from_year": 1958, "to_year": 1961},
        3: {"from_year": 1958, "to_year": 1962},
        4: {"from_year": 1958, "to_year": 1963},
    }

    try:
        if batch_number in hardcoded_batches:
            from_year = hardcoded_batches[batch_number]['from_year']
            to_year = hardcoded_batches[batch_number]['to_year']
        elif batch_number >= 5:
            from_year = 1960 + batch_number - 7
            to_year = 1960 + batch_number - 1
        else:
            raise ValueError("Invalid batch number. Batch number must be 1 or greater.")
    except Exception as e:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": str(e)
        }, status=status.HTTP_400_BAD_REQUEST)

    # Apply changes
    fcc_details.from_year = from_year
    fcc_details.to_year = to_year
    fcc_details.batch_number = batch_number
    fcc_details.save(update_fields=['from_year', 'to_year', 'batch_number'])

    return None  # Success, no error response

def validate_cadet_input(user_id, data):
    """
    Validate cadet input using dynamic field configuration
    """
    # Check if user_id is present
    if not user_id:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "User ID is required."
        }, status=status.HTTP_400_BAD_REQUEST)

    # Validate user_id is an integer
    try:
        user_id = int(user_id)
    except ValueError:
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Invalid input: 'user_id' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)

    # Use dynamic validation for FCCDetails fields
    is_valid, errors = DynamicValidationService.validate_model_data(
        'FCCDetails', 
        data, 
        exclude_fields=['user']  # Don't validate user field here as it's handled above
    )
    
    if not is_valid:
        return DynamicValidationService.create_error_response(
            errors, 
            "Please check the required fields and try again."
        )
    
    return None  # No errors

    
    # Old code
    # if not user_id:
    #     return Response({
    #         "status"        : "failed",
    #         "status_code"   : status.HTTP_400_BAD_REQUEST,
    #         "message"       : "User ID is required."
    #     }, status=status.HTTP_400_BAD_REQUEST)
        
    # try:
    #     if user_id:
    #         user_id = int(user_id)
    # except ValueError:
    #     return Response({
    #         "status"        : "failed",
    #         "status_code"   : status.HTTP_400_BAD_REQUEST,
    #         "message"       : "Invalid input: 'user_id' must be a valid integer."
    #     }, status=status.HTTP_400_BAD_REQUEST)

    # if not cadet_name or not house or not to_year:
    #     return Response({
    #         "status"        : "failed",
    #         "status_code"   : status.HTTP_400_BAD_REQUEST,
    #         "message"       : "All required fields (cadet_name, house, to_year) must be provided."
    #     }, status=status.HTTP_400_BAD_REQUEST)
    
    return None  # Input is valid

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_update_fcc_details(request):
    user_id          = request.data.get('user_id')
    cadet_name       = request.data.get('cadet_name')
    cadet_number_get = request.data.get('cadet_number')
    house            = request.data.get('house')
    to_year          = request.data.get('to_year')
    from_year       = request.data.get('from_year')  # Not used in this function, but can be useful for validation
    batch_number     = request.data.get('batch_number')
    is_alive         = request.data.get('is_alive', True)  # Default to True if not provided
    
    # Prepare data for validation
    validation_data = {
        'cadet_name': cadet_name,
        'cadet_number': cadet_number_get,
        'house': house,
        'to_year': to_year,
        'from_year': from_year,
        'batch_number': batch_number,
        'is_alive': is_alive
    }
    
    validation_response = validate_cadet_input(user_id, validation_data)
    if validation_response:
        return validation_response

    is_allowed, target_user, error_response = validate_user_update_permissions(request, user_id)
    if not is_allowed:
        return error_response

    if cadet_number_get:
        try:
            cadet_number_get = int(cadet_number_get)  # Convert cadet_number to an integer
        except ValueError:
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "Invalid input: 'cadet_number' must be a valid integer."
            }, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        # The above code is defining a variable `batch_number` in Python.
        batch_number = int(batch_number) 
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_400_BAD_REQUEST,
            "message"       : "Invalid input: 'batch_number' must be a valid integer."
        }, status=status.HTTP_400_BAD_REQUEST)
    
    current_year = datetime.now().year
    max_valid_batch_number = current_year - 1959

    if batch_number < 1 or batch_number > max_valid_batch_number:
        return Response(
            {
                "status"        : "Failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : f"Batch number is not available. Please select a batch number between 1 and {max_valid_batch_number} inclusive.",
            },
            status=status.HTTP_400_BAD_REQUEST
        )


    try:
        with transaction.atomic():
            fcc_details     = FCCDetails.objects.filter(user=target_user).first()

            if fcc_details:
                
                
                if from_year:
                    
                    try:
                        from_year = int(from_year)  # Convert from_year to an integer
                    except ValueError:
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_400_BAD_REQUEST,
                            "message"       : "Invalid input: 'from_year' must be a valid integer."
                        }, status=status.HTTP_400_BAD_REQUEST)
                    #("From Year 1", from_year)
                    
                    try:
                        to_year = int(to_year)  # Convert to_year to int
                    except ValueError:
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "Invalid input: 'to_year' must be a valid integer."
                        }, status=status.HTTP_400_BAD_REQUEST)
                                    
                    if from_year > to_year:
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_400_BAD_REQUEST,
                            "message"       : "From year cannot be greater than To year."
                        }, status=status.HTTP_400_BAD_REQUEST)
                        
                    #("From Year", from_year)
                    if from_year < 1958:
                        return Response({
                            "status"        : "failed",
                            "status_code"   : status.HTTP_400_BAD_REQUEST,
                            "message"       : "From year cannot be less than 1958."
                        }, status=status.HTTP_400_BAD_REQUEST)
                    
                    # Only allow changing from_year if user has a role with slug 'super_admin'
                    if not request.user.roles.filter(role__slug='super_admin').exists():
                        #("User does not have permission to change from year.")
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_403_FORBIDDEN,
                            "message": "You do not have permission to change the from year. Only Super Admin can edit from year."
                        }, status=status.HTTP_403_FORBIDDEN)

                fcc_details_before = get_fcc_old_data(target_user.id)

                if cadet_number_get != fcc_details.cadet_number:
                        # Check if cadet_number already exists in FCCDetails
                    if FCCDetails.objects.filter(cadet_number=cadet_number_get).exclude(user=target_user).exists():
                        return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_400_BAD_REQUEST,
                        "message"       : "Cadet number already exists for another user."
                        }, status=status.HTTP_400_BAD_REQUEST)
                        
                if batch_number:
                    if batch_number != fcc_details.batch_number:
                        # Batch number is changing, so update batch and IGNORE to_year input
                        result = update_batch_number(fcc_details, batch_number, request.user)
                        if isinstance(result, Response):
                            return result
                        # Don't update to_year at all if batch_number changed
                        # Batch number is the same as before
                    elif to_year and batch_number == fcc_details.batch_number:
                            # Only update to_year if it's different from current
                            if int(to_year) != fcc_details.to_year:
                                validated_to_year = validate_to_year(to_year, fcc_details.from_year, fcc_details.to_year)
                                if isinstance(validated_to_year, Response):
                                    return validated_to_year  # Error response
                                if validated_to_year is not None:
                                    to_year = validated_to_year
                                fcc_details.to_year = int(to_year)

                fcc_details.cadet_name  = cadet_name
                fcc_details.house       = house
                fcc_details.updated_at  = now()
                fcc_details.cadet_number= cadet_number_get
                fcc_details.from_year    = from_year if from_year else fcc_details.from_year
                
                fcc_details.save(update_fields=['cadet_name', 'house', 'to_year', 'updated_at' , 'cadet_number', 'from_year']) 
                # Update cadet_number in User model
                target_user.cadet_number = cadet_number_get
                target_user.cadet_name   = cadet_name
                target_user.batch_number = batch_number
                target_user.save(update_fields=['cadet_number' , 'cadet_name' , 'batch_number'])
                
                log_fcc_details_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='update',  # or 'create'
                    instance_before=fcc_details_before,
                    instance_after=fcc_details
                )
                
                # #("batch_number", batch_number)
                response_status         = status.HTTP_200_OK
                response_message        = "FCCDetails updated successfully."
                
            else:
                
                if FCCDetails.objects.filter(cadet_number=cadet_number_get).exclude(user=target_user).exists():
                        return Response({
                        "status"        : "failed",
                        "status_code"   : status.HTTP_400_BAD_REQUEST,
                        "message"       : "Cadet number already exists for another user."
                        }, status=status.HTTP_400_BAD_REQUEST)

                fcc_details = FCCDetails.objects.create(
                    cadet_number= cadet_number_get,
                    user        = target_user,
                    cadet_name  = cadet_name,
                    house       = house,
                    to_year     = int(to_year),
                    # from_year   = int(from_year) if from_year else "",  # Default to 1958 if not provided
                )

                if batch_number:
                    result = update_batch_number(fcc_details, batch_number, request.user)
                    if isinstance(result, Response):
                        return result 

                # Update cadet_number in User model
                target_user.cadet_number = cadet_number_get
                target_user.cadet_name   = cadet_name
                target_user.batch_number = batch_number
                target_user.save(update_fields=['cadet_number' , 'cadet_name' , 'batch_number'])
                
                log_fcc_details_change(
                    performed_by=request.user,
                    target_user=target_user,
                    operation='create',
                    instance_after=fcc_details
                )
                
                response_status = status.HTTP_201_CREATED
                response_message = "FCCDetails created successfully."
                
            return Response({
                "status"        : "success",
                "status_code"   : response_status,
                "message"       : response_message,
                "id"            : fcc_details.id,
                "from_year"    : fcc_details.from_year,
                "to_year"      : fcc_details.to_year,
                "user_id"       : target_user.id,
            }, status=response_status)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
## Get Request user fcc data
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_self_fcc_details(request):

    try:
        # Get the user_id from query parameters
        user_id = request.query_params.get('user_id')

        # If user_id is provided, fetch that user, else default to the logged-in user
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

        # Retrieve FCCDetails instance for the specified user
        fcc_details = FCCDetails.objects.filter(user=user).first()

        if fcc_details:
            
            user_cadet_number = user.cadet_number
            user_batch_number = user.batch_number
            # Prepare the data to be returned, defaulting to an empty string if the attribute is None
            fcc_data = {
                "cadet_name"    : getattr(fcc_details, 'cadet_name', "") or "",
                "house"         : getattr(fcc_details, 'house', "") or "",
                "cadet_number"  : user_cadet_number or "",
                "batch_number"  : user_batch_number or "",
                "from_year"     : getattr(fcc_details, 'from_year', "") or "",
                "to_year"       : getattr(fcc_details, 'to_year', "") or "",
            }

            return Response({
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "data"          : fcc_data
            }, status=status.HTTP_200_OK)

        else:
            
            user_cadet_number = user.cadet_number
            # #("user_cadet_number", user_cadet_number)
            user_batch_number = user.batch_number
            # #("user_batch_number", user_batch_number)
            # Prepare the data to be returned, defaulting to an empty string if the attribute is None
            fcc_data = {
                "cadet_name"    : "",
                "house"         :  "",
                "cadet_number"  : user_cadet_number or "",
                "batch_number"  : user_batch_number or "",
                "from_year"     :  "",
                "to_year"       :  "",
            }

            return Response({
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "data"          : fcc_data
            }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "status"        : "failed",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
