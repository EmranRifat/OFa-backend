from django.contrib import admin
from .models import FCCDetailsLog, ImagesLog , PersonalDetailsLog
from .models import EducationLog
from .models import ProfessionLog
from .models import MaritalDetailsLog
from .models import NextGenDetailsLog
from .models import RoleAssignmentLog

# Register your models here.
@admin.register(FCCDetailsLog)
class FCCDetailsLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'cadet_name_old',
        'cadet_name_new',
        'cadet_number_old',
        'cadet_number_new',
        'batch_number_old',
        'batch_number_new',
        'house_old',
        'house_new',
        'from_year_old',
        'from_year_new',
        'to_year_old',
        'to_year_new',
        'timestamp',
    )
    list_filter = ('operation', 'performed_by', 'target_user', 'house_new', 'house_old', 'timestamp')
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'cadet_name_old',
        'cadet_name_new',
        'cadet_number_old',
        'cadet_number_new',
        'house_old',
        'house_new',
        'description',
    )
    readonly_fields = [f.name for f in FCCDetailsLog._meta.fields]
    
@admin.register(PersonalDetailsLog)
class PersonalDetailsLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'full_name_old',
        'full_name_new',
        'date_of_birth_old',
        'date_of_birth_new',
        'cell_old',
        'cell_new',
        'whatsapp_old',
        'whatsapp_new',
        'facebook_old',
        'facebook_new',
        'linkedin_old',
        'linkedin_new',
        'instagram_old',
        'instagram_new',
        'twitter_old',
        'twitter_new',
        'telegram_old',
        'telegram_new',
        'website_old',
        'website_new',
        'present_address_old',
        'present_address_new',
        'permanent_address_old',
        'permanent_address_new',
        'blood_group_old',
        'blood_group_new',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'blood_group_new',
        'blood_group_old',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'full_name_old',
        'full_name_new',
        'cell_old',
        'cell_new',
        'whatsapp_old',
        'whatsapp_new',
        'facebook_old',
        'facebook_new',
        'linkedin_old',
        'linkedin_new',
        'instagram_old',
        'instagram_new',
        'twitter_old',
        'twitter_new',
        'telegram_old',
        'telegram_new',
        'website_old',
        'website_new',
        'present_address_old',
        'present_address_new',
        'permanent_address_old',
        'permanent_address_new',
        'description',
    )
    readonly_fields = [f.name for f in PersonalDetailsLog._meta.fields]
    

@admin.register(EducationLog)
class EducationLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'college_name_old',
        'college_name_new',
        'qualification_old',
        'qualification_new',
        'subject_old',
        'subject_new',
        'passing_year_old',
        'passing_year_new',
        'current_old',
        'current_new',
        'grade_old',
        'grade_new',
        'institution_type_old',
        'institution_type_new',
        'description_old',
        'description_new',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'college_name_new',
        'qualification_new',
        'subject_new',
        'passing_year_new',
        'current_new',
        'institution_type_new',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'college_name_old',
        'college_name_new',
        'qualification_old',
        'qualification_new',
        'subject_old',
        'subject_new',
        'grade_old',
        'grade_new',
        'description',
        'description_old',
        'description_new',
    )
    readonly_fields = [f.name for f in EducationLog._meta.fields]
    


@admin.register(ProfessionLog)
class ProfessionLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'organization_name_old',
        'organization_name_new',
        'department_old',
        'department_new',
        'designation_old',
        'designation_new',
        'from_year_old',
        'from_year_new',
        'to_year_old',
        'to_year_new',
        'current_old',
        'current_new',
        'profession_type_old',
        'profession_type_new',
        'profession_subtype_old',
        'profession_subtype_new',
        'custom_profession_type_old',
        'custom_profession_type_new',
        'custom_profession_subtype_old',
        'custom_profession_subtype_new',
        'location_old',
        'location_new',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'organization_name_new',
        'department_new',
        'designation_new',
        'from_year_new',
        'to_year_new',
        'current_new',
        'profession_type_new',
        'profession_subtype_new',
        'custom_profession_type_new',
        'custom_profession_subtype_new',
        'location_new',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'organization_name_old',
        'organization_name_new',
        'department_old',
        'department_new',
        'designation_old',
        'designation_new',
        'profession_type_old',
        'profession_type_new',
        'profession_subtype_old',
        'profession_subtype_new',
        'custom_profession_type_old',
        'custom_profession_type_new',
        'custom_profession_subtype_old',
        'custom_profession_subtype_new',
        'location_old',
        'location_new',
        'description',
    )
    readonly_fields = [f.name for f in ProfessionLog._meta.fields]

@admin.register(MaritalDetailsLog)
class MaritalDetailsLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'marital_status_old',
        'marital_status_new',
        'spouse_name_old',
        'spouse_name_new',
        'spouse_profession_old',
        'spouse_profession_new',
        'spouse_dob_old',
        'spouse_dob_new',
        'spouse_blood_group_old',
        'spouse_blood_group_new',
        'date_of_marriage_old',
        'date_of_marriage_new',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'marital_status_new',
        'spouse_blood_group_new',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'spouse_name_old',
        'spouse_name_new',
        'spouse_profession_old',
        'spouse_profession_new',
        'description',
    )
    readonly_fields = [f.name for f in MaritalDetailsLog._meta.fields]

@admin.register(NextGenDetailsLog)
class NextGenDetailsLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'name_old',
        'name_new',
        'relationship_old',
        'relationship_new',
        'sex_old',
        'sex_new',
        'dob_old',
        'dob_new',
        'profession_type_old',
        'profession_type_new',
        'custom_profession_type_old',
        'custom_profession_type_new',
        'blood_group_old',
        'blood_group_new',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'relationship_new',
        'sex_new',
        'profession_type_new',
        'custom_profession_type_new',
        'blood_group_new',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'name_old',
        'name_new',
        'profession_type_old',
        'profession_type_new',
        'custom_profession_type_old',
        'custom_profession_type_new',
        'description',
    )
    readonly_fields = [f.name for f in NextGenDetailsLog._meta.fields]

@admin.register(ImagesLog)
class ImagesLogAdmin(admin.ModelAdmin):
    list_display = (
        'operation',
        'performed_by',
        'target_user',
        'portrait_image_status',
        'family_image_status',
        'timestamp',
    )
    list_filter = (
        'operation',
        'performed_by',
        'target_user',
        'portrait_image_status',
        'family_image_status',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'portrait_image_status',
        'family_image_status',
        'description',
    )
    readonly_fields = [f.name for f in ImagesLog._meta.fields]
    
    
@admin.register(RoleAssignmentLog)
class RoleAssignmentLogAdmin(admin.ModelAdmin):
    list_display = (
        'action',
        'performed_by',
        'target_user',
        'role_name',
        'timestamp',
    )
    list_filter = (
        'action',
        'performed_by',
        'target_user',
        'role_name',
        'timestamp',
    )
    search_fields = (
        'performed_by__username',
        'target_user__username',
        'role_name',
    )
    readonly_fields = [f.name for f in RoleAssignmentLog._meta.fields]