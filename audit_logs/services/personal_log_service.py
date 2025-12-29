from audit_logs.models import PersonalDetailsLog
from fcc_app.models import PersonalDetails
from copy import deepcopy

def get_personal_old_data(user_id):
    """
    Fetch PersonalDetails instance and return a deepcopy as 'before' snapshot.
    """
    try:
        personal_instance = PersonalDetails.objects.get(user__id=user_id)
        return deepcopy(personal_instance)
    except PersonalDetails.DoesNotExist:
        return None

def log_personal_details_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
    """
    Logs create, update, or delete actions on PersonalDetails using only changed fields.
    """
    if not instance_before and not instance_after:
        return

    def normalize(value):
        if value is None:
            return None
        return str(value).strip()

    def has_changed(field):
        old_val = normalize(getattr(instance_before, field, None)) if instance_before else None
        new_val = normalize(getattr(instance_after, field, None)) if instance_after else None
        return old_val != new_val, old_val, new_val

    changed_fields = {}
    fields = [
        'full_name', 'date_of_birth', 'cell', 'whatsapp', 'facebook', 'linkedin',
        'instagram', 'twitter', 'telegram', 'website', 'social_media',
        'present_address', 'permanent_address', 'blood_group'
    ]

    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return  # No real differences — skip log

    PersonalDetailsLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"PersonalDetails {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )