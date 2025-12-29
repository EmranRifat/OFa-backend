from rest_framework import serializers
from .models import User, Role, UserRole

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name']

class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ['id', 'user', 'role']

class UserSerializer(serializers.ModelSerializer):
    roles = serializers.StringRelatedField(many=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'batch_number', 'profile_status', 'roles', 'is_password_set']

# serializers.py


