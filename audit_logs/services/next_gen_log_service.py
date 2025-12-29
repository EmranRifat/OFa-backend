from audit_logs.models import NextGenDetailsLog
from copy import deepcopy

from fcc_app.models import NextGenDetails

def get_nextgen_old_data(detail_id):
    try:
        return deepcopy(NextGenDetails.objects.get(id=detail_id))
    except NextGenDetails.DoesNotExist:
        return None

def log_nextgen_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
    if not instance_before and not instance_after:
        return

    def get_val(obj, field):
        if not obj:
            return None
        if field == 'profession_type':
            return getattr(obj.profession_type, 'name', None)
        return getattr(obj, field, None)

    def has_changed(field):
        old_val = get_val(instance_before, field)
        new_val = get_val(instance_after, field)
        return old_val != new_val, old_val, new_val

    fields = [
        'name', 'relationship', 'sex', 'dob', 'profession_type',
        'custom_profession_type', 'blood_group'
    ]

    changed_fields = {}
    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return

    NextGenDetailsLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"NextGenDetails {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )
