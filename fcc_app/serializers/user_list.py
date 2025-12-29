# serializers.py
from rest_framework import serializers

from fcc_app.models import FCCHouseNames
from users.models import InviteLog, User

class BatchNumberSerializer(serializers.Serializer):
    batch_number = serializers.IntegerField()

class HouseDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = FCCHouseNames
        fields = ['id', 'house_name' , 'house_color']
        

class AwaitingOnboardingUserSerializer(serializers.ModelSerializer):
    last_invite_data = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [ 'uuid' ,'cadet_name', 'cadet_number' ,'email', 'batch_number', 'username', 'last_invite_data']

    def get_last_invite_data(self, obj):
        invite = InviteLog.objects.filter(to_email=obj.email).order_by('-created_at').first()
        if invite:
            return invite.created_at.strftime('%Y-%b-%d %I:%M:%S %p')
        return None
