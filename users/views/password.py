import random
from datetime                   import timedelta
from rest_framework.views       import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response    import Response
from rest_framework             import status
from django.contrib.auth.hashers import check_password
from django.utils               import timezone
from fcc_app.models import EmailLog
from users.models               import User, VerificationCode
from django.core.mail           import EmailMessage
from rest_framework.views       import APIView
from django.conf                import settings

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password    = request.data.get('old_password')
        new_password    = request.data.get('new_password')
        user            = request.user

        if not check_password(old_password, user.password):
            return Response({
                'status'        : 'error',
                'status_code'   : status.HTTP_400_BAD_REQUEST,
                'message'       : 'Old password is incorrect'
                }, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        return Response({
            'status'        : 'success',
            'status_code'   : status.HTTP_200_OK,
            'message'       : 'Password changed successfully'
            }, status=status.HTTP_200_OK)


class ForgotPasswordView(APIView):
    def post(self, request):
        email = request.data.get('email')
        # Check if user exists
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({
                'status'        : 'error',
                'status_code'   : status.HTTP_404_NOT_FOUND,
                'message'       : 'No account found with the provided email address.'
                }, status=status.HTTP_404_NOT_FOUND)

        # Generate a random 6-digit code
        verification_code = f"{random.randint(100000, 999999)}"

        # Save or update the VerificationCode entry
        code_entry, created = VerificationCode.objects.get_or_create(user=user)
        code_entry.code = verification_code
        code_entry.expiry_time = timezone.now() + timedelta(minutes=10)  # Code valid for 10 minutes
        code_entry.save()

        # Compose the email
        subject = "Password Reset Request - OFA Directory"
        body = f"""
        Dear {user.username},

        We received a request to reset the password for your account on the OFA Directory.

        To proceed with resetting your password, please use the verification code provided below:

        Verification Code: {verification_code}

        This code will expire in 10 minutes.

        If you did not request this, please ignore this email or contact support if you have concerns.

        Best regards,
        OFA Directory Team
        """
        email_message = EmailMessage(subject, body, settings.EMAIL_HOST_USER, [email])
        email_status = "Sent"
        try:
            email_message.send(fail_silently=False)
        except Exception as email_error:
            email_status = f"Failed: {str(email_error)}"

        # Add email log entry
        EmailLog.objects.create(
            email=email,
            subject=subject,
            body=body,
            status=email_status,
            sent_at=timezone.now()
        )

        return Response({
            'status'        : 'success',
            'status_code'   : status.HTTP_200_OK,
            'email'         : email, # For testing purposes
            'verification_code': verification_code, # For testing purposes
            'message'       : 'A verification code has been sent to your email address.'
            }, status=status.HTTP_200_OK)
    
class VerifyCodeView(APIView):
    def post(self, request):
        email           = request.data.get('email')
        code            = request.data.get('code')
        new_password    = request.data.get('new_password')

        if code:
            if len(code) != 6 or not code.isdigit():
                return Response({
                    'status'        : 'error',
                    'status_code'   : status.HTTP_400_BAD_REQUEST,
                    'message'       : 'The verification code must be exactly 6 digits.'
                    }, status=status.HTTP_400_BAD_REQUEST)
        
        if new_password:
            if len(new_password) < 8:
                return Response({
                    'status'        : 'error',
                    'status_code'   : status.HTTP_400_BAD_REQUEST,
                    'message'       : 'The new password must be at least 8 characters long.'
                    }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if user exists
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(

                {
                    'status'        : 'error',
                    'status_code'   : status.HTTP_404_NOT_FOUND,
                    'message'       : 'No account found with the provided email address.'
                }, status=status.HTTP_404_NOT_FOUND)

        # Check if the code exists and is valid
        try:
            code_entry = VerificationCode.objects.get(user=user, code=code)
            if not code_entry.is_valid():
                return Response({
                    'status'        : 'error',
                    'status_code'   : status.HTTP_400_BAD_REQUEST,
                    'message'       : 'The verification code is invalid or expired.'
                    }, status=status.HTTP_400_BAD_REQUEST)
        except VerificationCode.DoesNotExist:
            return Response({
                
                'status'        : 'error',
                'status_code'   : status.HTTP_400_BAD_REQUEST,
                'message'       : 'The verification code is not valid.'
                }, status=status.HTTP_400_BAD_REQUEST)

        # Reset the password
        user.set_password(new_password)
        user.save()

        # Delete the code after successful verification
        code_entry.delete()

        return Response({
            'status'        : 'success',
            'status_code'   : status.HTTP_200_OK,
            'message'       : 'Your password has been reset successfully.'
            }, status=status.HTTP_200_OK)
