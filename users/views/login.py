import os
from rest_framework.views                   import APIView
from rest_framework.response                import Response
from rest_framework                         import status
from django.contrib.auth                    import authenticate
from core.jwt                               import UserTokenObtainPairSerializer
from rest_framework_simplejwt.tokens        import RefreshToken
from rest_framework.permissions             import AllowAny 
from core.settings                          import PUBLIC_KEY_PATH
from users.models                           import Permission, User, UserRole
from rest_framework.decorators              import api_view, permission_classes
from rest_framework_simplejwt.views         import TokenVerifyView
from rest_framework_simplejwt.exceptions    import InvalidToken, TokenError
from rest_framework_simplejwt.state         import token_backend
from rest_framework_simplejwt.tokens        import UntypedToken
from django.conf                            import settings
from rest_framework.permissions             import AllowAny, IsAuthenticated
from django.http                            import JsonResponse
from datetime                               import datetime, timedelta
from core.settings                          import FRONTEND_URL_FOR_SET_COOKIES
class LogoutAPIView(APIView):
    # permission_classes = [IsAuthenticated]
    def get(self, request, *args, **kwargs):
            
        response_data = {
            "status": "success",
            "message": "Logout Successful",
        }
        
        # if request.user:
        #     permissions = request.user.get_permissions()
        #     #('permissions', permissions)

        expire_date = datetime.utcnow() + timedelta(seconds=5)
        response = JsonResponse(response_data, status=status.HTTP_200_OK)

        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"

        # Delete cookies
        response.delete_cookie(
            "refresh", 
            domain=FRONTEND_URL_FOR_SET_COOKIES, 
            path="/"  # Only include supported arguments
        )
        response.delete_cookie(
            "access", 
            domain=FRONTEND_URL_FOR_SET_COOKIES, 
            path="/"  # Only include supported arguments
        )
        # response.delete_cookie('access')
        # response.delete_cookie('refresh')
        # response = jwt_cookie_logout(response)
    
        return response

    def options(self, request, *args, **kwargs):
        response = JsonResponse({}, status=status.HTTP_204_NO_CONTENT)
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"

        return response
    
# def get_prioritized_roles(user):
#     user_roles_qs = UserRole.objects.filter(user=user).select_related('role')
#     role_names = set(user_roles_qs.values_list('role__name', flat=True))
#     prioritized_roles = []

#     if "Super Admin" in role_names:
#         #("User has Super Admin role")
#         # Always include Super Admin
#         prioritized_roles.append("Super Admin")
#         # Include Batch Admin if present
#         if "Batch Admin" in role_names:
#             prioritized_roles.append("Batch Admin")
#         # Skip General User and Master Admin
#     elif "Batch Admin" in role_names and "General User" in role_names:
#         prioritized_roles.append("Batch Admin")
#     elif "General User" in role_names and "Master Admin" in role_names:
#         prioritized_roles.append("General User")
#     elif "General User" in role_names:
#         prioritized_roles.append("General User")
#     elif "Batch Admin" in role_names:
#         prioritized_roles.append("Batch Admin")
#     # Skip Master Admin-only users

#     return prioritized_roles


class LoginAPIView(APIView):
    """
    Custom Login API using the UserTokenObtainPairSerializer.
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            return JsonResponse({
                "status"        : "error",
                "status_code"   : 400,
                "message"       : "Email and password are required."
            }, status=400)
        
        if email:
            
            email = email.strip().lower()  # Normalize email input
            
            try:
                user = User.objects.get(email=email)  # Check if email exists
            except User.DoesNotExist:
                return JsonResponse({
                    "status": "error",
                    "status_code": 404,
                    "message": "Account with this email not found."
                }, status=404)
        
        user = authenticate(request, username=email, password=password)
        if user is None:
            return JsonResponse({
                "status"      : "error",
                "status_code" : 401,
                "message"     : "Invalid password."
            }, status=401)

        if not user.is_superuser and not user.email_verified:
            return JsonResponse({
                "status"        : "error",
                "status_code"   : 403,
                "message"       : "Email is not verified."
            }, status=403)

        if not user.is_active:
            return JsonResponse({
                "status"        : "error",
                "status_code"   : 403,
                "message"       : "User is not active."
            }, status=403)
        
        if not user.email_verified:
            return JsonResponse({
                "status"        : "error",
                "status_code"   : 403,
                "message"       : "Email is not verified."
            }, status=403)
        
        is_production       = os.getenv("DJANGO_ENV") == "production"
        token_serializer    = UserTokenObtainPairSerializer()
        refresh             = token_serializer.get_token(user)
        access              = refresh.access_token
        serializer          = UserTokenObtainPairSerializer.get_token(user)
        
        roles_with_permissions = []
        
        # Return all roles with their permissions (no prioritization)
        user_roles = UserRole.objects.filter(user=user).select_related('role')

        for user_role in user_roles:
            role = user_role.role

            # Handle Superuser separately
            if role.name == "Superuser":
                all_permissions = Permission.objects.all().values_list('name', flat=True)
                roles_with_permissions.append({
                    "role_id": None,
                    "role_name": "Superuser",
                    # "role_permissions": list(all_permissions),
                })
            else:
                role_permissions = role.permissions.values_list('name', flat=True)
                roles_with_permissions.append({
                    "role_id": role.id,
                    "role_name": role.name,
                    # "role_permissions": list(role_permissions),
                })

        
        data = {
            "status"        : "success",
            "status_code"   : 5001,
            "message"       : "Login Successful",
            "data": {
                "id"            : user.id,
                "username"      : user.username,
                "cadet_name"    : user.cadet_name if user.cadet_name else "",
                "cadet_number"  : user.cadet_number,
                "batch_number"  : user.batch_number,
                "profile_status": user.get_profile_status_display(),
                "email_verified": user.email_verified,
                "uuid"          : str(user.uuid),
                "email"         : user.email,
                "roles"         : roles_with_permissions,
                "refresh"       : str(refresh),
                "access"        : str(access),
            },
        }

        expire_date     = datetime.utcnow() + timedelta(seconds=3600)
        response        = JsonResponse(data, status=status.HTTP_200_OK)
        response.set_cookie('refresh', str(refresh), expires=expire_date)
        response.set_cookie('access', str(access), expires=expire_date)
        return response

class CustomTokenVerifyView(TokenVerifyView):
    def post(self, request, *args, **kwargs):
        try:
            # Validate the token using the parent class's logic
            super().post(request, *args, **kwargs)

            # Extract the token from the request data
            token = request.data.get('token')
            if not token:
                raise InvalidToken("Token is required")

            # Decode the token to get its data
            token_data = UntypedToken(token)
            decoded_data = token_backend.decode(token)

            # Fetch user details if needed
            user_id = decoded_data.get("user_id")
            user = User.objects.filter(id=user_id).first()

            roles_with_permissions = []
            if user.is_superuser:
                # Superuser has all permissions, no specific role ID
                all_permissions = Permission.objects.all().values_list('name', flat=True)
                roles_with_permissions.append({
                    "role_id"           : None,
                    "role_name"         : "Superuser",
                    "role_permissions"  : list(all_permissions)
                })
            else:
                # Fetch roles and permissions for regular users
                user_roles = UserRole.objects.filter(user=user).select_related('role')
                for user_role in user_roles:
                    role = user_role.role
                    role_permissions = role.permissions.values_list('name', flat=True)
                    roles_with_permissions.append({
                        "role_id"           : role.id,
                        "role_name"         : role.name,
                        "role_permissions"  : list(role_permissions)
                    })
                    
            if user:
                # Add custom claims based on user details
                decoded_data["username"]        = user.username
                decoded_data["cadet_name"]      = user.cadet_name if user.cadet_name else ""
                decoded_data["email"]           = user.email
                decoded_data["email_verified"]  = user.email_verified
                decoded_data["roles"]           = roles_with_permissions
                decoded_data["profile_status"]  = user.get_profile_status_display()
                # permissions = set()
                # for role in user.roles.select_related('role').all():
                #     permissions.update(role.role.permissions.values_list('name', flat=True))
                # decoded_data["permissions"] = list(permissions)

            return Response({
                "status"        : "success",
                "status_code"   : status.HTTP_200_OK,
                "message"       : "Token is valid",
                "data"          : decoded_data }, status=status.HTTP_200_OK
                )
        except TokenError as e:
            error_message = getattr(e, 'detail', 'Invalid token')
            return Response({
                "status"        : "failed",
                "status_code"   : status.HTTP_401_UNAUTHORIZED,
                "message"       : error_message }, status=status.HTTP_401_UNAUTHORIZED
                )

@api_view(['GET'])
@permission_classes([AllowAny])
def get_public_key(request):
    """
    API endpoint to fetch the public key.
    Returns the public key in PEM format.
    """
    try:
        # Ensure the public key file exists
        if not PUBLIC_KEY_PATH.exists():
            return Response({
                "status"        : "error",
                "status_code"   : status.HTTP_404_NOT_FOUND,
                "message"       : "Public key not found."}, status=404)

        # Read the public key
        with open(PUBLIC_KEY_PATH, 'r') as key_file:
            public_key = key_file.read()

        # Return the public key as a response
        return Response({
            "status"        : "success",
            "status_code"   : status.HTTP_200_OK,
            "public_key"    : public_key}, status=200)
        
    except Exception as e:
        return Response({
            "status"        : "error",
            "status_code"   : status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message"       : f"An error occurred: {str(e)}"}, status=500) 