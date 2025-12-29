from audit_logs.models import MaritalDetailsLog
from copy import deepcopy

from fcc_app.models import MaritalDetails

def get_marital_old_data(user_id):
    try:
        return deepcopy(MaritalDetails.objects.get(user__id=user_id))
    except MaritalDetails.DoesNotExist:
        return None

def log_marital_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
    if not instance_before and not instance_after:
        return

    def get_val(obj, field):
        return getattr(obj, field, None) if obj else None

    def has_changed(field):
        old_val = get_val(instance_before, field)
        new_val = get_val(instance_after, field)
        return old_val != new_val, old_val, new_val

    fields = [
        'marital_status', 'spouse_name', 'spouse_dob',
        'spouse_blood_group', 'date_of_marriage'
    ]

    changed_fields = {}
    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return  # No actual changes

    MaritalDetailsLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"MaritalDetails {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )
