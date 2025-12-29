def generate_reinvite_email_body(cadet_name, reset_link):
    """
    Generate the email body for reinviting users to complete their onboarding.
    
    Args:
        cadet_name (str): The name of the cadet being reinvited
        reset_link (str): The registration link for the user
        
    Returns:
        str: The formatted email body
    """
    body = f"""Assalamualaikum {cadet_name if cadet_name else ''},

We hope this message finds you well. We noticed that your onboarding for the OFA Directory is still pending, and we would be delighted to welcome you to our community.

Whenever you have a moment, please use the link below to complete your registration:

{reset_link}

If you have any questions or need any assistance, please feel free to reply to this email. We're here to help.

Thank you so much, and we look forward to having you with us!
"""
    return body


def generate_reinvite_email_subject():
    """
    Generate the email subject for reinviting users.
    
    Returns:
        str: The email subject
    """
    return "Gentle Reminder: Please Onboard to OFA Directory"