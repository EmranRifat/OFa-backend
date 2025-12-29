from django.core.mail import EmailMessage
from django.conf import settings
from django.utils import timezone
from fcc_app.models import EmailLog  # Adjust import as needed


def send_invitation_email(request_user, to_email, token, log=True):
    subject = "Welcome to the OFA Directory"
    reset_link = f"{settings.RESET_LINK_BASE}/reg_invited_user/?token={token}"

    body = f"""Assalamalaikum.

Welcome to the OFA Directory project. We are in the process of data collection for our OFA Directory.

Please follow the link below to confirm your information:

{reset_link}

Thank you!
"""
    email_message = EmailMessage(subject, body, settings.EMAIL_HOST_USER, [to_email])
    email_status = "Sent"

    try:
        email_message.send(fail_silently=False)
    except Exception as e:
        email_status = f"Failed: {str(e)}"

    # Optionally log email
    if log:
        EmailLog.objects.create(
            user=request_user,
            email=to_email,
            subject=subject,
            body=body,
            status=email_status,
            sent_at=timezone.now()
        )

    return {
        "status": email_status,
        "reset_link": reset_link
    }


def send_bulk_invitation_email(request_user, to_email, token, log=True):
    subject = "Welcome to the OFA Directory"
    reset_link = f"{settings.RESET_LINK_BASE}/reg_invited_user/?token={token}"
    body = f"""Assalamalaikum,

Welcome to the OFA Directory project. Please follow the link below to confirm your information:

{reset_link}

This invitation will expire in 7 days.

Thank you!
"""

    email_message = EmailMessage(subject, body, settings.EMAIL_HOST_USER, [to_email])
    email_status = "Sent"

    try:
        email_message.send(fail_silently=False)
    except Exception as e:
        email_status = f"Failed: {str(e)}"

    if log:
        EmailLog.objects.create(
            user=request_user,
            email=to_email,
            subject=subject,
            body=body,
            status=email_status,
            sent_at=timezone.now()
        )

    return email_status, reset_link



def send_promotion_email(request_user, to_email, promoted_roles, log=True):
    role_list = ', '.join(promoted_roles)
    subject = "Congratulations on Your New Role in the OFA Directory"
    
    body = f"""Assalamualaikum,

We are pleased to inform you that you have been selected as {role_list} in the OFA Directory system.

This role carries important responsibilities. Please login to your account and review your dashboard to get started with your new privileges.

We trust you will carry out your duties with the sincerity and discipline that we associate with the spirit of a Cadet College.

If you have any questions or need assistance, feel free to contact the system administrator.

Warm regards,

OFA Directory Team
"""
    email_message = EmailMessage(subject, body, settings.EMAIL_HOST_USER, [to_email])
    email_status = "Sent"

    try:
        email_message.send(fail_silently=False)
    except Exception as e:
        email_status = f"Failed: {str(e)}"

    if log:
        EmailLog.objects.create(
            user=request_user,
            email=to_email,
            subject=subject,
            body=body,
            status=email_status,
            sent_at=timezone.now()
        )

    return {
        "status": email_status
    }
