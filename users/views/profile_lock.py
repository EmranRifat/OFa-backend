from rest_framework.views       import APIView
from rest_framework.response    import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework             import status

class ToggleLockProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        action = request.data.get("action")  # Expecting "lock" or "unlock"
        user = request.user

        if action == "lock":
            if user.lock_profile:
                return Response(
                    {
                        "status"        : "error",
                        "status_code"   : status.HTTP_400_BAD_REQUEST,
                        "message"       : "Your profile is already locked."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.lock_profile = True
            user.save()
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "Your profile has been locked successfully."},
                status=status.HTTP_200_OK
            )

        elif action == "unlock":
            if not user.lock_profile:
                return Response(
                    {
                        "status"        : "error",
                        "status_code"   : status.HTTP_400_BAD_REQUEST,
                        "message"       : "Your profile is already unlocked."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.lock_profile = False
            user.save()
            return Response(
                {
                    "status"        : "success",
                    "status_code"   : status.HTTP_200_OK,
                    "message"       : "Your profile has been unlocked successfully."},
                status=status.HTTP_200_OK
            )

        else:
            return Response(
                {
                    "status"        : "error",
                    "status_code"   : status.HTTP_400_BAD_REQUEST,
                    "error"         : "Invalid action. Please specify 'lock' or 'unlock'."},
                status=status.HTTP_400_BAD_REQUEST
            )
