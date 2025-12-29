from django.urls import path
from .views.login import LoginAPIView , get_public_key , CustomTokenVerifyView, LogoutAPIView
from .views.onboard import OnboardUser , VerifyTokenAndSetPasswordView ,get_role , validate_token_check , BulkOnboardUsers , ReinviteOnboardUser
# from rest_framework_simplejwt.views import TokenRefreshView
from .views.profile_lock import ToggleLockProfileView
from .views.password        import ChangePasswordView , ForgotPasswordView , VerifyCodeView

urlpatterns = [
    path('v1/login/',                   LoginAPIView.as_view(), name='login'),
    path('v1/logout/',                  LogoutAPIView.as_view(), name='logout'),
    
    path('v1/get-role/',                get_role, name='get-role'),
    path('v1/onboard-user/',            OnboardUser.as_view(), name='invite user'),
    path('v1/bulk-invite-user/' ,       BulkOnboardUsers.as_view(), name='bulk-invite-user'),
    path('v1/reinvite-user/',           ReinviteOnboardUser.as_view(), name='reinvite-user'),
    
    path('v1/validate-token/',          validate_token_check, name='validate-token'),
    
    path('v1/verify-token-set-password/', VerifyTokenAndSetPasswordView.as_view(), name='verify-token-set-password'),

    path('v1/toggle-lock-profile/',     ToggleLockProfileView.as_view(), name='toggle-lock-profile'),
    
    path('v1/change-password/',         ChangePasswordView.as_view(), name='change-password'),
    
    path('v1/forgot-password/',         ForgotPasswordView.as_view(), name='forgot-password'),
    path('v1/verify-code/',             VerifyCodeView.as_view(), name='verify-code'),
    
    path("v1/fetch-public-key/",        get_public_key, name="fetch-public-key"),
    path("v1/token/verify/",            CustomTokenVerifyView.as_view(), name="token-verify"),
]
