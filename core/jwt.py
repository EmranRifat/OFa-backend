from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model

User = get_user_model()

# Custom serializer for adding extra claims to the token
class UserTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    # def get_token(cls, user):
    #     token = super().get_token(user)

    #     # Add custom claims
    #     token['uuid'] = str(user.uuid)  # Add the user's UUID
    #     token['email'] = user.email  # Add the user's email
    #     # token['phone_number'] = user.phone_number  # Add the phone number
        
    #     # Add any other fields you need
    #     token['is_email_verified'] = user.email_verified
    def get_token(cls, user):
        token = super().get_token(user)

        # Add custom claims
        token['uuid'] = str(user.uuid)  # Add the user's UUID
        token['email'] = user.email  # Add the user's email
        token['username'] = user.username  # Add the user's username
        token['cadet_number'] = user.cadet_number  # Add the user's username
        

        # Add batch number if available (assuming batch_number is a field in the User model)
        if hasattr(user, 'batch_number'):
            token['batch_number'] = user.batch_number

        # Add roles and permissions
        roles = user.roles.select_related('role').all()  # Access related roles
        role_names = [role.role.name for role in roles]
        token['roles'] = role_names

        # Fetch permissions for the roles
        permissions = set()
        for role in roles:
            permissions.update(role.role.permissions.values_list('name', flat=True))
        token['permissions'] = list(permissions)  # Include permissions as a list in the token

        # Add email verification status
        token['is_email_verified'] = user.email_verified
        
        # Add cadet name if available (assuming cadet_name is a field in the User model)
        if hasattr(user, 'cadet_name'):
            token['cadet_name'] = user.cadet_name

        return token

        # return token

# Custom view for token generation using the custom serializer
class UserTokenObtainPairView(TokenObtainPairView):
    serializer_class = UserTokenObtainPairSerializer
