# from django.db.models.signals import post_migrate
# from django.dispatch import receiver
# from .models import Permission, Role


# @receiver(post_migrate)
# def create_default_roles(sender, **kwargs):
#     if sender.name == "users":
#         default_roles = [
#             "Superuser",
#             "Super Admin",
#             "Master Admin",
#             "Batch Admin",
#             "General User",
#             "Teacher",
#         ]

#         for role_name in default_roles:
#             Role.objects.get_or_create(name=role_name)

#         permissions = [
#             "Can add admin",
#             "Can add representative",
#             "Can add normal user",
#             "Can edit user",
#         ]

#         for permission_name in permissions:
#             Permission.objects.get_or_create(name=permission_name)

#         # Assign permissions to roles
#         superadmin_role = Role.objects.get(name='Super Admin')
#         admin_role = Role.objects.get(name='Master Admin')
#         representative_role = Role.objects.get(name='Batch Admin')
#         normal_user_role = Role.objects.get(name='General User')

#         # Permissions for Super Admin
#         add_admin_permission = Permission.objects.get(name="Can add admin")
#         superadmin_role.permissions.add(add_admin_permission)

#         # Permissions for Master Admin
#         add_representative_permission = Permission.objects.get(name="Can add representative")
#         add_normal_user_permission = Permission.objects.get(name="Can add normal user")
#         can_edit_permission = Permission.objects.get(name="Can edit user")
#         admin_role.permissions.add(add_representative_permission, add_normal_user_permission, can_edit_permission)

#         # Permissions for Batch Admin
#         representative_role.permissions.add(add_normal_user_permission)  # Can only add normal users

#         # Permissions for General User
#         normal_user_role.permissions.add(can_edit_permission)  