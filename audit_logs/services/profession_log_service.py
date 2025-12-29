from copy import deepcopy
from audit_logs.models import ProfessionLog
from fcc_app.models import Profession

def get_profession_old_data(profession_id):
    try:
        profession = Profession.objects.get(id=profession_id)
        return deepcopy(profession)
    except Profession.DoesNotExist:
        return None

def log_profession_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
    if not instance_before and not instance_after:
        return

    def get_val(instance, field):
        val = getattr(instance, field, None)
        if field in ['profession_type', 'profession_subtype']:
            return val.name if val else None
        return str(val).strip() if val is not None else None

    def has_changed(field):
        old_val = get_val(instance_before, field) if instance_before else None
        new_val = get_val(instance_after, field) if instance_after else None
        return old_val != new_val, old_val, new_val

    fields = [
        'organization_name', 'department', 'designation', 'from_year', 'to_year',
        'current', 'profession_type', 'profession_subtype', 'custom_profession_type',
        'custom_profession_subtype', 'location'
    ]

    changed_fields = {}
    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return

    ProfessionLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"Profession {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )
