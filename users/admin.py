from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import InviteLog, InviteToken, User, Role, UserRole , Permission
from django import forms
from fcc_app.models import FCCDetails , FCCHouseNames
from .models import BulkInviteLog
        

class FCCDetailsInlineForm(forms.ModelForm):
    class Meta:
        model = FCCDetails
        fields = 'cadet_name', 'cadet_number', 'batch_number', 'house', 'from_year', 'to_year'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Get all house names and set them as choices for the house field
        house_names = FCCHouseNames.objects.values_list('house_name', flat=True)
        self.fields['house'] = forms.ChoiceField(
            choices=[(name, name) for name in house_names],
            required=False,
            widget=forms.Select
        )

    def clean(self):
        cleaned_data = super().clean()
        from_year = cleaned_data.get('from_year')
        to_year = cleaned_data.get('to_year')

        if from_year and to_year and to_year < from_year:
            raise forms.ValidationError(
                "The 'to year' cannot be earlier than the 'from year'."
            )

        return cleaned_data

# class FCCDetailsInlineForm(forms.ModelForm):
#     class Meta:
#         model = FCCDetails
#         fields = 'cadet_name', 'cadet_number', 'batch_number', 'house', 'from_year', 'to_year'

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         # Get all house names and set them as choices for the house field
#         house_names = FCCHouseNames.objects.values_list('house_name', flat=True)
#         self.fields['house'] = forms.ChoiceField(
#             choices=[(name, name) for name in house_names],
#             required=False,
#             widget=forms.Select
#         )

        
class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 1  # Number of blank rows to display for adding roles
    autocomplete_fields = ['role']  # Enable searching for roles in case of many roles

class FCCDetailsInline(admin.StackedInline):
    model = FCCDetails
    can_delete = False
    verbose_name_plural = 'FCC Details'
    form = FCCDetailsInlineForm  # Use the custom form
    
class CustomUserAdmin(UserAdmin):
    def get_roles(self, obj):
        """
        Display a comma-separated list of roles for the user.
        """
        return ", ".join([role.role.name for role in obj.roles.all()])
    get_roles.short_description = 'Roles'

    # Fields to display in the admin list view
    list_display = (
        'id', 'email', 'username', 'cadet_number', 'get_roles',
        'profile_status', 'is_staff', 'is_active', 'created_at', 'updated_at',
    )
    list_filter = ('is_staff', 'is_active', 'email_verified', 'profile_status')
    search_fields = ('email', 'cadet_number', 'username')
    ordering = ('-created_at',)
    readonly_fields = ('uuid', 'created_at', 'updated_at')

    # Fields for the detailed admin view
    fieldsets = (
        (None, {'fields': ('email', 'username', 'uuid', 'password')}),
        ('Permissions', {'fields': ('is_staff', 'is_active', 'is_superuser', 'groups', 'user_permissions')}),
        ('Personal Info', {'fields': ('cadet_name', 'batch_number', 'cadet_number', 
                                      'profile_status', 'email_verified', 'is_password_set')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2', 'is_staff', 'is_active'),
        }),
    )

    inlines = [UserRoleInline , FCCDetailsInline]  
    
class RoleAdmin(admin.ModelAdmin):
    list_display    = ('name',)
    search_fields   = ('name',)

class UserRoleAdmin(admin.ModelAdmin):
    list_display    = ('user', 'role', 'created_at', 'updated_at')
    list_filter     = ('role',)
    search_fields   = ('user__email', 'user__username', 'role__name')
    readonly_fields = ('created_at', 'updated_at')  # Make these fields read-only

class PermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_roles')  # Replace 'roles' with a custom method

    # Custom method to display roles
    def get_roles(self, obj):
        return ", ".join(role.name for role in obj.roles.all())  # List roles as a string
    get_roles.short_description = 'Roles'  # Set the column title

class InviteTokenAdmin(admin.ModelAdmin):
    list_display    = ('token', 'email', 'expire_at', 'created_at', 'updated_at')
    search_fields   = ('token', 'email')
    list_filter     = ('expire_at', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')
    
    def save_model(self, request, obj, form, change):
        # Optionally, add custom save logic if needed before saving the model
        super().save_model(request, obj, form, change)
class InviteLogAdmin(admin.ModelAdmin):
    list_display    = ('from_user', 'to_email', 'role_name', 'created_at', 'updated_at')
    search_fields   = ('from_user__username', 'to_email', 'role_name')
    list_filter     = ('created_at', 'updated_at', 'from_user')
    readonly_fields = ('created_at', 'updated_at')
    
    def save_model(self, request, obj, form, change):
        # Optionally, add custom save logic if needed before saving the model
        super().save_model(request, obj, form, change)

class BulkInviteLogAdmin(admin.ModelAdmin):
    list_display = ('file_name', 'uploaded_by', 'created_at', 'updated_at', 'is_successful', 'is_deleted')
    search_fields = ('file_name', 'uploaded_by__username')
    list_filter = ('is_successful', 'is_deleted', 'created_at', 'uploaded_by')
    readonly_fields = ('created_at', 'updated_at')

admin.site.register(BulkInviteLog, BulkInviteLogAdmin)
admin.site.register(InviteToken, InviteTokenAdmin)
admin.site.register(InviteLog, InviteLogAdmin)
admin.site.register(Permission, PermissionAdmin)
admin.site.register(User, CustomUserAdmin)
admin.site.register(Role, RoleAdmin)
admin.site.register(UserRole, UserRoleAdmin)
