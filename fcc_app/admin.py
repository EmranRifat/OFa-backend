from django.contrib import admin
from .models import (
    EmailLog,
    FCCDetails,
    FCCHouseNames,
    PersonalDetails,
    Education,
    Profession,
    Achievement,
    MaritalDetails,
    NextGenDetails,
    Images,
    ProfessionSubType,
    ProfessionType,
    FieldConfiguration,
)

@admin.register(FCCDetails)
class FCCDetailsAdmin(admin.ModelAdmin):
    list_display = ('user', 'cadet_name', 'cadet_number' , 'batch_number', 'house', 'from_year', 'to_year', 'created_at', 'updated_at')
    search_fields = ('cadet_name', 'batch_number', 'house')
    list_filter = ('from_year', 'to_year')

@admin.register(PersonalDetails)
class PersonalDetailsAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'date_of_birth', 'cell', 'whatsapp', 'website', 'created_at', 'updated_at')
    search_fields = ('full_name', 'cell', 'whatsapp')
    list_filter = ('date_of_birth',)

@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = (  'id','user', 'college_name', 'qualification', 'subject', 'institution_type' , 'passing_year', 'current' , 'created_at', 'updated_at')
    search_fields = ('college_name', 'qualification', 'subject')
    list_filter = ('passing_year',)

@admin.register(Profession)
class ProfessionAdmin(admin.ModelAdmin):
    list_display = ( 'id','user', 'organization_name', 'department', 'designation', 'from_year', 'to_year', 'current' , 'created_at', 'updated_at')
    search_fields = ('organization_name', 'department', 'designation')
    list_filter = ('from_year', 'to_year')

@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'description', 'created_at', 'updated_at')
    search_fields = ('title',)
    list_filter = ('created_at',)

@admin.register(MaritalDetails)
class MaritalDetailsAdmin(admin.ModelAdmin):
    list_display = ('user', 'marital_status', 'spouse_name', 'spouse_dob', 'spouse_blood_group',  'date_of_marriage' ,'created_at', 'updated_at')
    search_fields = ('spouse_name',)
    list_filter = ('marital_status', 'spouse_blood_group')

@admin.register(NextGenDetails)
class NextGenDetailsAdmin(admin.ModelAdmin):
    list_display = ( 'id' ,'user', 'name', 'sex', 'dob', 'blood_group', 'created_at', 'updated_at')
    search_fields = ('name',)
    list_filter = ('sex', 'blood_group', 'dob')

@admin.register(Images)
class ImagesAdmin(admin.ModelAdmin):
    list_display = ('user', 'portrait_image', 'family_image', 'created_at', 'updated_at')
    search_fields = ('user__username',)


# Registering the model to appear in the admin interface
class FCCHouseNamesAdmin(admin.ModelAdmin):
    # Fields to display in the list view
    list_display = ('house_name', 'house_color', 'created_at', 'updated_at')
    
    # Add search functionality
    search_fields = ('house_name',)
    
    # Add filters to filter by house color
    list_filter = ('house_color',)
    
    # Customize the form layout in the admin interface (optional)
    fieldsets = (
        (None, {
            'fields': ('house_name', 'house_color')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    # Prevent editing the 'created_at' field in the admin (optional)
    readonly_fields = ('created_at', 'updated_at')


# Register the model and the custom admin class
admin.site.register(FCCHouseNames, FCCHouseNamesAdmin)


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'email', 'subject', 'sent_at', 'status', 'error')
    search_fields = ('email', 'subject', 'status')
    list_filter = ('status', 'sent_at')
    readonly_fields = ('sent_at',)
    
    
@admin.register(ProfessionType)
class ProfessionTypeAdmin(admin.ModelAdmin):
    list_display = ( 'id','name', 'slug', 'description', 'is_deleted', 'created_at', 'updated_at')
    search_fields = ('name', 'slug', 'description')
    list_filter = ('is_deleted', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ProfessionSubType)
class ProfessionSubTypeAdmin(admin.ModelAdmin):
    list_display = ( 'id','name', 'slug', 'profession_type', 'is_deleted', 'created_at', 'updated_at')
    search_fields = ('name', 'slug', 'profession_type__name')
    list_filter = ('profession_type', 'is_deleted', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')


@admin.register(FieldConfiguration)
class FieldConfigurationAdmin(admin.ModelAdmin):
    list_display = ('model_name', 'field_name', 'field_type', 'is_required', 'is_active', 'help_text_short')
    list_filter = ('model_name', 'field_type', 'is_required', 'is_active')
    search_fields = ('model_name', 'field_name', 'help_text')
    list_editable = ('is_required', 'is_active')
    ordering = ('model_name', 'field_name')
    list_per_page = 50
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('model_name', 'field_name', 'field_type'),
            'description': 'Select the model and field you want to configure'
        }),
        ('Validation Rules', {
            'fields': ('is_required', 'is_active', 'help_text'),
            'description': 'Configure field requirements and help text'
        }),
        ('Advanced Validation', {
            'fields': ('validation_regex', 'min_length', 'max_length'),
            'classes': ('collapse',),
            'description': 'Advanced validation rules (optional)'
        })
    )
    
    def help_text_short(self, obj):
        """Display shortened help text in list view"""
        if obj.help_text:
            return obj.help_text[:50] + "..." if len(obj.help_text) > 50 else obj.help_text
        return "-"
    help_text_short.short_description = "Help Text"
    
    def changelist_view(self, request, extra_context=None):
        """Add extra context to changelist view"""
        extra_context = extra_context or {}
        extra_context['title'] = 'Field Configuration - Control which fields are required for each model'
        return super().changelist_view(request, extra_context=extra_context)
    
    actions = ['make_required', 'make_optional', 'activate_fields', 'deactivate_fields']
    
    def make_required(self, request, queryset):
        """Bulk action to make fields required"""
        updated = queryset.update(is_required=True)
        self.message_user(request, f'{updated} fields marked as required.')
    make_required.short_description = "Mark selected fields as required"
    
    def make_optional(self, request, queryset):
        """Bulk action to make fields optional"""
        updated = queryset.update(is_required=False)
        self.message_user(request, f'{updated} fields marked as optional.')
    make_optional.short_description = "Mark selected fields as optional"
    
    def activate_fields(self, request, queryset):
        """Bulk action to activate fields"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} fields activated.')
    activate_fields.short_description = "Activate selected fields"
    
    def deactivate_fields(self, request, queryset):
        """Bulk action to deactivate fields"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} fields deactivated.')
    deactivate_fields.short_description = "Deactivate selected fields"