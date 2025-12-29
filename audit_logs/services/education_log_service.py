from audit_logs.models import EducationLog
from fcc_app.models import Education
from copy import deepcopy

def get_education_old_data(education_id):
    try:
        education_instance = Education.objects.get(id=education_id)
        return deepcopy(education_instance)
    except Education.DoesNotExist:
        return None

def log_education_change(performed_by, target_user, operation, instance_before=None, instance_after=None):
    if not instance_before and not instance_after:
        return

    def normalize(value):
        return str(value).strip() if value is not None else None

    def has_changed(field):
        old_val = getattr(instance_before, field, None) if instance_before else None
        new_val = getattr(instance_after, field, None) if instance_after else None
        return old_val != new_val, old_val, new_val

    fields = [
        'college_name', 'qualification', 'subject', 'passing_year', 'current',
        'grade', 'institution_type', 'description'
    ]

    changed_fields = {}
    for field in fields:
        changed, old_val, new_val = has_changed(field)
        if changed:
            changed_fields[f"{field}_old"] = old_val
            changed_fields[f"{field}_new"] = new_val

    if not changed_fields:
        return  # Nothing changed, skip

    EducationLog.objects.create(
        performed_by=performed_by,
        target_user=target_user,
        operation=operation,
        description=f"Education {operation} by {performed_by.email} for {target_user.email}.",
        **changed_fields
    )
