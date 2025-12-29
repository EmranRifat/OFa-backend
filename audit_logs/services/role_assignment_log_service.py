# services/role_assignment_log_service.py

from audit_logs.models import RoleAssignmentLog

def log_role_assignments(performed_by, target_user, roles_promoted, roles_demoted):
    logs = []

    for role in roles_promoted:
        logs.append(RoleAssignmentLog(
            performed_by=performed_by,
            target_user=target_user,
            action='promote',
            role_name=role
        ))

    for role in roles_demoted:
        logs.append(RoleAssignmentLog(
            performed_by=performed_by,
            target_user=target_user,
            action='demote',
            role_name=role
        ))

    RoleAssignmentLog.objects.bulk_create(logs)
