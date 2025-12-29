# audit_logs/services/fcc_log_service.py

from audit_logs.models import FCCDetailsLog
from fcc_app.models import FCCDetails
from copy import deepcopy

def get_fcc_old_data(user_id):
    """
    Fetch FCCDetails instance and return a deepcopy as 'before' snapshot.
    """
    try:
        fcc_instance = FCCDetails.objects.get(user__id=user_id)
        return deepcopy(fcc_instance)
    except FCCDetails.DoesNotExist:
        return None

def log_fcc_details_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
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
    fields = ['cadet_name', 'cadet_number', 'batch_number', 'house', 'from_year', 'to_year']

    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return  # No real differences — skip log

    FCCDetailsLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"FCCDetails {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )