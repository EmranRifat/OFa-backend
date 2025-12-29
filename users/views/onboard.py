
from django.conf                    import settings
from django.core.mail               import EmailMessage
from django.db                      import transaction
from rest_framework.views           import APIView
from rest_framework.response        import Response
from rest_framework.permissions     import IsAuthenticated
from rest_framework                 import status
from django.contrib.auth.hashers    import make_password
from fcc_app.models                 import FCCDetails
from users.models                   import BulkInviteLog, InviteLog, InviteToken, User, Role, UserRole
from rest_framework.permissions     import AllowAny
from django.db                      import IntegrityError
from rest_framework.decorators      import api_view, permission_classes
from core.settings                  import RESET_LINK_BASE
from django.utils                   import timezone
from datetime                       import datetime
from fcc_app.models                 import EmailLog
from rest_framework.parsers         import MultiPartParser
from openpyxl                       import load_workbook
from django.core.files.storage      import default_storage
import time, os, hashlib
from users.utils.email_utils import send_invitation_email , send_bulk_invitation_email
from users.utils.email_helper import generate_reinvite_email_body, generate_reinvite_email_subject
from fcc_app.permissions import IsAdminOrSuperadmin, IsMasterAdmin, IsSuperadmin

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_role(request):
    # Get the current user
    user = request.user

    # Get all roles associated with the user using UserRole model
    user_roles = UserRole.objects.filter(user=user)

    # If the user has no roles, return an empty list
    if not user_roles:
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "data"          : []  # Return an empty list if no roles are found
        }, status=status.HTTP_200_OK)

    # Get the role names assigned to the user
    user_role_names = [user_role.role.name for user_role in user_roles]

    # Retrieve all roles
    roles = Role.objects.all()

    # Case 1: If the user has 'Super Admin', show all roles except 'Superuser' and 'Super Admin'
    if 'Super Admin' in user_role_names:
        # roles = roles.exclude(name__in=['Super Admin' , 'General User'])
        roles = roles.exclude(slug__in=['super_admin' , 'general_user'])

    # Case 2: If the user is 'Master Admin', show only 'Batch Admin' and 'General User'
    elif 'Master Admin' in user_role_names:
        roles = roles.exclude(slug__in=['super_admin', 'master_admin'])

    # Case 3: If the user has 'Batch Admin' role, show only 'General User' roles
    elif 'Batch Admin' in user_role_names:
        roles = roles.exclude(slug__in=['super_admin', 'master_admin' , 'batch_admin' ])
    
    # Case 4: If the user has 'General User' role, show only 'General User' roles
    elif 'General User' in user_role_names:
        roles = roles.exclude(slug__in=['super_admin', 'master_admin' , 'batch_admin' , 'general_user'])

    # If no roles are found after filtering, return an empty list
    if not roles:
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "data"          : []  # Return an empty list if no roles are found
        }, status=status.HTTP_200_OK)

    # Format roles as a list of dictionaries with 'id' and 'role_name'
    formatted_roles = [{"id": role.pk, "role_name": role.name} for role in roles]
    # formatted_roles = [{"id": role.pk, "role_name": "Cadet" if role.name == "General User" else role.name} for role in roles]
    return Response({
        "status"        : "success",
        "status_code"   : status.HTTP_200_OK,
        "data"          : formatted_roles  # Each role is now a dictionary with 'id' and 'role_name'
    }, status=status.HTTP_200_OK)
    
class OnboardUser(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):

        email           = request.data.get("email")
        batch_number    = request.data.get("batch_number")
        cadet_name      = request.data.get("cadet_name")
        cadet_number    = request.data.get("cadet_number")
        
        ######################
        # For future use
        # is_alive        = request.data.get("is_alive") # By default it is True
        
        # if is_alive:
        #     if is_alive == 'true':
        #         is_alive_status = True
        #     elif is_alive == 'false':
        #         is_alive_status = False
        #     else:
        #         return Response(
        #             {
        #                 "status"        : "Failed",
        #                 "status_code"   : status.HTTP_400_BAD_REQUEST,
        #                 "message"       : "is_alive must be a boolean value."
        #             },
        #             status=status.HTTP_400_BAD_REQUEST
        #         )
        # else :
        #     is_alive_status = True
        ######################
        
        # Validate required fields
        if not email :
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "Email is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        if not batch_number:
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "Batch number is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        if not cadet_number:
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "Cadet number is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            batch_number = int(batch_number)
        except ValueError:
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "Batch number must be an integer."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if the cadet number has more than 4 digits
        if len(str(cadet_number)) > 4:
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "The cadet number you entered is too long. Please ensure it does not exceed 4 digits."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            cadet_number = int(cadet_number)
        except ValueError:
            return Response(
                {
                    "status"        : "Failed",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "message"       : "Cadet number must be an integer."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        user_roles = UserRole.objects.filter(user=request.user).values_list('role__name', flat=True)

        # #(user_roles)
        # Check if the user has 'Super Admin', 'Master Admin', or 'Batch Admin' role
        if not (
            "Super Admin" in user_roles
            or "Master Admin" in user_roles
            or "Batch Admin" in user_roles
            or "General User" in user_roles
        ):
            return Response(
                {
                    "status": "Failed",
                    "status_code": status.HTTP_403_FORBIDDEN,
                    "message": "Only admin-level users or general users can invite a Cadet."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # If the user has 'Batch Admin' role
        if "Batch Admin" in user_roles:
            # Check if the user has only the 'Batch Admin' role (not 'Master Admin' or 'Super Admin')
            if not ("Master Admin" in user_roles or "Super Admin" in user_roles):
                # A Batch Admin without higher roles can only add users from the same batch
                if str(request.user.batch_number) != str(batch_number):
                    return Response(
                        {
                            "status": "Failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "A Batch Admin can only invite Cadet's from the same batch."
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        # Calculate the maximum valid batch number based on the current year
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
        
        email = email.strip().lower()  # Normalize email to lowercase and strip whitespace
        
        
        # Check if the email is already in use
        if User.objects.filter(email=email).exists():
            return Response(
            {
                "status"        : "Failed",
                "status_code"   : status.HTTP_400_BAD_REQUEST,
                "message"       : "Email is already in exists."
            },
            status=status.HTTP_400_BAD_REQUEST
            )
        
                
        if cadet_number:
            if User.objects.filter(cadet_number=cadet_number).exists():
                return Response(
                    {
                        "status"        : "Failed",
                        "status_code"   : status.HTTP_409_CONFLICT,
                        "message"       : "Cadet Number already exists."
                    },
                    status=status.HTTP_409_CONFLICT
                )
        
        hardcoded_batches = {
            1: {"from_year": 1958, "to_year": 1960},
            2: {"from_year": 1958, "to_year": 1961},
            3: {"from_year": 1958, "to_year": 1962},
            4: {"from_year": 1958, "to_year": 1963},
        }
        
        # Calculate the year range
        if batch_number in hardcoded_batches:
            from_year = hardcoded_batches[batch_number]['from_year']
            to_year = hardcoded_batches[batch_number]['to_year']
        elif batch_number >= 5:
            from_year = 1960 + batch_number - 7
            to_year = 1960 + batch_number - 1
        else:
            raise ValueError("Invalid batch number. Batch number must be 1 or greater.")
        
        try:
            with transaction.atomic():
                # Create the user
                user = User.objects.create(
                    email               = email,
                    cadet_name          = cadet_name if cadet_name else "",
                    batch_number        = batch_number,
                    cadet_number        = cadet_number,
                    is_password_set     = False,
                    profile_status      = 0,
                    
                )

                # Assign role (example: Super Admin)
                get_normal_user_role = Role.objects.get(name="General User")
                UserRole.objects.create(user=user, role=get_normal_user_role)

                # Generate the timestamp
                timestamp = str(int(time.time()))  # Current timestamp as a string

                username_get = user.username
                salt = os.urandom(10).hex() 
                # Combine user data and timestamp
                raw_data = f"{email}|{batch_number}|{username_get}|{timestamp}|{salt}"

                # Generate a short token
                token_hash  = hashlib.sha256(raw_data.encode()).hexdigest()[:10]
                short_token = f"{token_hash}.{salt}.{timestamp}"  # Include timestamp in the token

                
                # Create an InviteToken entry
                InviteToken.objects.create(
                    email  = email,
                    token  = short_token
                )
                
                # Create an InviteLog entry
                InviteLog.objects.create(
                    from_user   = request.user,
                    to_email    = email,
                    role_name   = get_normal_user_role.name,
                )

                # Create FCCDetails         
                FCCDetails.objects.create(
                    user            = user,
                    cadet_number    = cadet_number ,
                    cadet_name      = cadet_name if cadet_name else "",
                    batch_number    = batch_number,
                    from_year       = from_year,
                    to_year         = to_year,
                    
                    #### For future use
                    # is_alive        = is_alive_status
                    ####
                )
                
                email_response  = send_invitation_email(request.user, email, short_token)
                
            return Response(
                    {
                        "status": "success",
                        "status_code": status.HTTP_201_CREATED,
                        "message": f"User created and email {email_response['status'].lower()} to {email}.",
                        # "reset_link": email_response['reset_link']
                    },
                    status=status.HTTP_201_CREATED,
                )
        except Exception as e:
            return Response(
                {
                "status"       : "failed", 
                "status_code"  : status.HTTP_400_BAD_REQUEST,
                "message"      : str(e)
                }, status=status.HTTP_400_BAD_REQUEST)

class VerifyTokenAndSetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token           = request.data.get("token")
        new_password    = request.data.get("password")

        if not token or not new_password:
            return Response(
                {
                    "status"       : "failed", 
                    "status_code"  : status.HTTP_400_BAD_REQUEST,
                    "message"      : "Token and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            # Split the token into hash and timestamp
            try:

                # Ensure the token has exactly 3 parts (token_hash, salt, timestamp)
                token_parts = token.split('.')
                if len(token_parts) != 3:
                    raise ValueError("Invalid token format")

                token_hash, salt, timestamp = token_parts
            except ValueError:
                return Response(
                    {
                        "status"       : "failed", 
                        "status_code"  : status.HTTP_400_BAD_REQUEST,
                        "message"      : "Invalid token format."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # current_time = int(time.time())
            # if current_time - int(timestamp) > 604800:  # 604800 seconds = 1 week
            #     return Response(
            #         {
            #             "status"        : "failed",
            #             "status_code"   : status.HTTP_400_BAD_REQUEST,
            #             "error"         : "The token has expired."
            #         },
            #         status=status.HTTP_400_BAD_REQUEST,
            #     )
            

            # Reconstruct the raw data for hashing
            users = User.objects.all()
            for user in users:
                raw_data = f"{user.email}|{user.batch_number}|{user.username}|{timestamp}|{salt}"
                expected_token_hash = hashlib.sha256(raw_data.encode()).hexdigest()[:10]

                if expected_token_hash == token_hash:
                    if user.is_password_set:
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "Your password has already been set. Please log in with your existing password."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # Move InviteToken check here (after user is found)
                    invite_token = InviteToken.objects.filter(token=token, email=user.email).first()
                    if not invite_token:
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "Invite token not found or invalid."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    if getattr(invite_token, "is_expired", False):
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "This invite token has expired."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    if getattr(invite_token, "is_used", False):
                        return Response({
                            "status": "failed",
                            "status_code": status.HTTP_400_BAD_REQUEST,
                            "message": "This invite token has already been used."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # Set the password
                    with transaction.atomic():
                        user.password = make_password(new_password)
                        user.is_password_set = True
                        user.email_verified = True
                        user.save()

                        invite_token.is_used = True
                        invite_token.is_expired = True
                        invite_token.save()

                    return Response({
                        "status": "success",
                        "status_code": status.HTTP_200_OK,
                        "message": "Password set successfully. You can now log in."
                    }, status=status.HTTP_200_OK)

            return Response(
                {
                    "status"       : "failed",
                    "status_code"  : status.HTTP_404_NOT_FOUND,
                    "message"      : "Invalid token or user not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except Exception as e:
            return Response(
                {
                    "status"       : "failed",
                    "status_code"  : 500,
                    "message"      : str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
@api_view(['POST'])
@permission_classes([AllowAny])
def validate_token_check(request):
    
    token = request.data.get('token')

    try:
        # Check if the token exists in the database
        invite_token = InviteToken.objects.filter(token=token).first()
        if not invite_token:
            return Response({
                'status'        : 'failed',
                'status_code'   : 400,
                'message'       : 'The token is invalid.'
            }, status=400)

        # Check if the token has expired
        if not invite_token:
            return Response(
                {
                    "status": "failed",
                    "status_code": status.HTTP_400_BAD_REQUEST,
                    "message": "Invite token not found or invalid."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if getattr(invite_token, "is_expired", False):
            return Response(
                {
                    "status": "failed",
                    "status_code": status.HTTP_400_BAD_REQUEST,
                    "message": "This invite token has expired."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if getattr(invite_token, "is_used", False):
            return Response(
                {
                    "status": "failed",
                    "status_code": status.HTTP_400_BAD_REQUEST,
                    "message": "This invite token has already been used."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Token is valid
        return Response({
            'status'        : 'success',
            'status_code'   : 200,
            'message'       : 'Token is valid.'
        }, status=200)

    except Exception as e:
        return Response({
            'status'        : 'failed',
            'status_code'   : 400,
            'message'       : f'Error while processing the token: {str(e)}'
        }, status=400)

class BulkOnboardUsers(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrSuperadmin]
    parser_classes = [MultiPartParser]

    def post(self, request):

        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({
                "status": "Failed",
                "status_code" : status.HTTP_400_BAD_REQUEST,
                "message": "No file uploaded."
            }, status=status.HTTP_400_BAD_REQUEST)

        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{request.user.id}_{file_obj.name}"
        audit_file_path = f"bulk_invites_audit/{filename}"
        default_storage.save(audit_file_path, file_obj)

        log_entry = BulkInviteLog.objects.create(
            uploaded_by=request.user,
            file_name=file_obj.name,
            file_path=audit_file_path,
        )

        try:
            with default_storage.open(audit_file_path, 'rb') as f:
                workbook = load_workbook(f, data_only=True)
                sheet = workbook.active

                headers = [cell.value.strip() if cell.value else "" for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
                expected_headers = {"Email", "Batch Number", "Cadet Name", "Cadet Number"}

                if not expected_headers.issubset(set(headers)):
                    return Response({
                        "status": "Failed",
                        "message": f"Missing required headers. Expected: {expected_headers}"
                    }, status=status.HTTP_400_BAD_REQUEST)

                header_map = {header: idx for idx, header in enumerate(headers)}
                total_records = 0
                created_count = 0
                skipped = []

                for row in sheet.iter_rows(min_row=2):
                    total_records += 1
                    try:
                        email = row[header_map['Email']].value
                        batch_number = row[header_map['Batch Number']].value
                        cadet_name = row[header_map['Cadet Name']].value
                        cadet_number = row[header_map['Cadet Number']].value

                        email = email.strip().lower() if email else None
                        
                        if not email or not batch_number or not cadet_number:
                            raise ValueError("Missing required fields.")

                        if User.objects.filter(email=email).exists():
                            raise ValueError("Email already exists.")

                        if User.objects.filter(cadet_number=cadet_number).exists():
                            raise ValueError("Cadet number already exists.")

                        try:
                            batch_number = int(batch_number)
                            cadet_number = int(cadet_number)
                        except ValueError:
                            raise ValueError("Batch number and cadet number must be integers.")

                        current_year = timezone.now().year
                        max_batch = current_year - 1959
                        if batch_number < 1 or batch_number > max_batch:
                            raise ValueError(f"Batch number must be between 1 and {max_batch}.")

                        hardcoded_batches = {
                            1: {"from_year": 1958, "to_year": 1960},
                            2: {"from_year": 1958, "to_year": 1961},
                            3: {"from_year": 1958, "to_year": 1962},
                            4: {"from_year": 1958, "to_year": 1963},
                        }

                        if batch_number in hardcoded_batches:
                            from_year = hardcoded_batches[batch_number]['from_year']
                            to_year = hardcoded_batches[batch_number]['to_year']
                        else:
                            from_year = 1960 + batch_number - 7
                            to_year = 1960 + batch_number - 1

                        with transaction.atomic():
                            user = User.objects.create(
                                email=email,
                                cadet_name=cadet_name,
                                batch_number=batch_number,
                                cadet_number=cadet_number,
                                is_password_set=False,
                                profile_status=0,
                            )

                            role = Role.objects.get(name="General User")
                            UserRole.objects.create(user=user, role=role)

                            # Token generation
                            token_timestamp = str(int(time.time()))
                            salt = os.urandom(10).hex()
                            raw_data = f"{email}|{batch_number}|{user.username}|{token_timestamp}|{salt}"
                            token_hash = hashlib.sha256(raw_data.encode()).hexdigest()[:10]
                            short_token = f"{token_hash}.{salt}.{token_timestamp}"

                            InviteToken.objects.create(email=email, token=short_token)
                            InviteLog.objects.create(from_user=request.user, to_email=email, role_name=role.name)

                            FCCDetails.objects.create(
                                user=user,
                                cadet_number=cadet_number,
                                cadet_name=cadet_name,
                                batch_number=batch_number,
                                from_year=from_year,
                                to_year=to_year,
                            )
                            email_status, reset_link = send_bulk_invitation_email(request.user, email, short_token)
        
                            created_count += 1

                    except Exception as e:
                        skipped.append({
                            "email": email or "",
                            "cadet_number": cadet_number or "",
                            "reason": str(e)
                        })

            # ✅ Mark log as successful if no internal error
            
            if not skipped:
                log_entry.is_successful = True
                log_entry.save()

            return Response({
                "status": "completed",
                "status_code": status.HTTP_200_OK,
                "message": f"Processed {total_records} records.",
                "total_records": total_records,
                "success_count": created_count,
                "failed_count": len(skipped),
                "skipped_details": skipped
            }, status=status.HTTP_200_OK)

        except Exception as e:
            log_entry.save()  # Update timestamp even on failure
            return Response({
                "status": "Failed",
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "message": f"Error processing file: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ReinviteOnboardUser(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrSuperadmin]

    def post(self, request):
        
        # admin_role_slugs = ['super_admin', 'master_admin']
        # user_roles = UserRole.objects.filter(user=request.user).select_related('role')
        # if not user_roles.filter(role__slug__in=admin_role_slugs).exists():
        #     return Response(
        #         {
        #             "status": "failed",
        #             "status_code": status.HTTP_403_FORBIDDEN,
        #             "message": "Only Super Admin or Master Admin can re-invite users."
        #         },
        #         status=status.HTTP_403_FORBIDDEN
        #     )
        # Accepts either a dict (single user) or list (bulk)
        data = request.data
        if isinstance(data, dict):
            users_data = [data]
        elif isinstance(data, list):
            users_data = data
        else:
            return Response(
                {"status": "failed", "message": "Invalid input format."},
                status=status.HTTP_400_BAD_REQUEST
            )

        successful = []
        failed = []

        for user_info in users_data:
            email = user_info.get("email")
            uuid = user_info.get("uuid")
            user_obj = None

            # Validation
            if not email or not uuid:
                failed.append({"email": email, "cadet_name": "", "reason": "Missing email or uuid"})
                continue
            
            email = email.strip().lower()  # Normalize email input
            # Fetch user
            try:
                
                user_obj = User.objects.get(uuid=uuid, email=email)
            except User.DoesNotExist:
                failed.append({"email": email, "cadet_name": "", "reason": "User not found with provided email and uuid"})
                continue

            # Only reinvite if password not set
            if user_obj.is_password_set:
                failed.append({"email": email, "cadet_name": getattr(user_obj, "cadet_name", ""), "reason": "Password already set"})
                continue

            # Get latest InviteToken (or create one if needed)
            invite_token_obj = InviteToken.objects.filter(email=email).order_by('-id').first()
            if not invite_token_obj:
                failed.append({"email": email, "cadet_name": getattr(user_obj, "cadet_name", ""), "reason": "Invite token not found"})
                continue
            
            short_token = invite_token_obj.token
            reset_link = f"{RESET_LINK_BASE}/reg_invited_user/?token={short_token}"

            # Generate reinvite email content using helper function
            cadet_name = getattr(user_obj, "cadet_name", "")
            subject = generate_reinvite_email_subject()
            body = generate_reinvite_email_body(cadet_name, reset_link)
            
            email_message = EmailMessage(subject, body, settings.EMAIL_HOST_USER, [email])
            email_status = "Sent"
            try:
                # email_message.send(fail_silently=False)
                # Log the successful email
                EmailLog.objects.create(
                    user=request.user,
                    email=email,
                    subject=subject,
                    body=body,
                    status="Sent",
                    sent_at=timezone.now()
                )
                successful.append({"email": email, "cadet_name": cadet_name})
            except Exception as e:
                email_status = f"Failed: {str(e)}"
                # Log the failed email
                EmailLog.objects.create(
                    user=request.user,
                    email=email,
                    subject=subject,
                    body=body,
                    status=email_status,
                    sent_at=timezone.now()
                )
                failed.append({"email": email, "cadet_name": cadet_name, "reason": str(e)})
            try:
                # Update the InviteToken to mark it as used
                if not invite_token_obj.is_reinvite:
                    invite_token_obj.is_reinvite = True
                invite_token_obj.total_reinvite += 1
                invite_token_obj.save()
            except Exception as e:
                failed.append({"email": email, "cadet_name": cadet_name, "reason": f"Failed to update invite token: {str(e)}"})
                continue
            
            if invite_token_obj:
                try:
                    
                    InviteLog.objects.create(
                        from_user=request.user,
                        to_email=email,
                        role_name="General User",
                        is_reinvite=True  
                    )
                except Exception as e:
                    #(f"Failed to log invite for {email}: {str(e)}")
                    failed.append({"email": email, "cadet_name": cadet_name, "reason": f"Failed to log invite: {str(e)}"})
                    continue

        return Response(
            {
                "status": "success",
                "status_code": status.HTTP_200_OK,
                "message": "Reinvite process completed.",
                "totaL_successful": len(successful),
                "total_failed": len(failed),
                "total_records": len(users_data),
                "successful": successful,
                "failed": failed,
            },
            status=status.HTTP_200_OK
        )
        