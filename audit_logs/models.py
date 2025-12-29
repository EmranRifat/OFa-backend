from django.db import models
from django.utils import timezone
from users.models import User

# FCC Details Log Model
class FCCDetailsLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    )

    performed_by     = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='fcc_log_actions',
        verbose_name="Action Performed By"
    )
    target_user      = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='fcc_logs',
        verbose_name="Target User"
    )
    operation        = models.CharField(max_length=10, choices=OPERATION_CHOICES)

    cadet_name_old   = models.CharField(max_length=100, null=True, blank=True)
    cadet_name_new   = models.CharField(max_length=100, null=True, blank=True)

    cadet_number_old = models.CharField(max_length=100, null=True, blank=True)
    cadet_number_new = models.CharField(max_length=100, null=True, blank=True)

    batch_number_old = models.IntegerField(null=True, blank=True)
    batch_number_new = models.IntegerField(null=True, blank=True)

    house_old        = models.CharField(max_length=50, null=True, blank=True)
    house_new        = models.CharField(max_length=50, null=True, blank=True)

    from_year_old    = models.PositiveIntegerField(null=True, blank=True)
    from_year_new    = models.PositiveIntegerField(null=True, blank=True)

    to_year_old      = models.PositiveIntegerField(null=True, blank=True)
    to_year_new      = models.PositiveIntegerField(null=True, blank=True)

    description      = models.TextField(null=True, blank=True)
    timestamp        = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "FCC Details Log"
        verbose_name_plural = "FCC Details Logs"

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.username} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"


# PersonalDetailsLog model to track changes in personal details
class PersonalDetailsLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    )

    performed_by     = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True,
        related_name='personal_log_actions',
        verbose_name="Action Performed By"
    )
    target_user      = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='personal_logs',
        verbose_name="Target User"
    )
    operation        = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description      = models.TextField()

    # Change-tracked fields
    full_name_old            = models.CharField(max_length=255, null=True, blank=True)
    full_name_new            = models.CharField(max_length=255, null=True, blank=True)

    date_of_birth_old        = models.DateField(null=True, blank=True)
    date_of_birth_new        = models.DateField(null=True, blank=True)

    cell_old                 = models.CharField(max_length=20, null=True, blank=True)
    cell_new                 = models.CharField(max_length=20, null=True, blank=True)

    whatsapp_old             = models.CharField(max_length=20, null=True, blank=True)
    whatsapp_new             = models.CharField(max_length=20, null=True, blank=True)

    facebook_old             = models.URLField(null=True, blank=True)
    facebook_new             = models.URLField(null=True, blank=True)

    linkedin_old             = models.URLField(null=True, blank=True)
    linkedin_new             = models.URLField(null=True, blank=True)

    instagram_old            = models.URLField(null=True, blank=True)
    instagram_new            = models.URLField(null=True, blank=True)

    twitter_old              = models.URLField(null=True, blank=True)
    twitter_new              = models.URLField(null=True, blank=True)

    telegram_old             = models.URLField(null=True, blank=True)
    telegram_new             = models.URLField(null=True, blank=True)

    website_old              = models.URLField(null=True, blank=True)
    website_new              = models.URLField(null=True, blank=True)

    social_media_old         = models.JSONField(null=True, blank=True)
    social_media_new         = models.JSONField(null=True, blank=True)

    present_address_old      = models.TextField(null=True, blank=True)
    present_address_new      = models.TextField(null=True, blank=True)

    permanent_address_old    = models.TextField(null=True, blank=True)
    permanent_address_new    = models.TextField(null=True, blank=True)

    blood_group_old          = models.IntegerField(null=True, blank=True)
    blood_group_new          = models.IntegerField(null=True, blank=True)

    timestamp                = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Personal Details Log"
        verbose_name_plural = "Personal Details Logs"

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.email} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"


class EducationLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    )

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='education_log_actions')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='education_logs')
    operation = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    # Tracked fields
    college_name_old = models.CharField(max_length=100, null=True, blank=True)
    college_name_new = models.CharField(max_length=100, null=True, blank=True)

    qualification_old = models.CharField(max_length=100, null=True, blank=True)
    qualification_new = models.CharField(max_length=100, null=True, blank=True)

    subject_old = models.CharField(max_length=100, null=True, blank=True)
    subject_new = models.CharField(max_length=100, null=True, blank=True)

    passing_year_old = models.PositiveIntegerField(null=True, blank=True)
    passing_year_new = models.PositiveIntegerField(null=True, blank=True)

    current_old = models.BooleanField(null=True)
    current_new = models.BooleanField(null=True)

    grade_old = models.CharField(max_length=100, null=True, blank=True)
    grade_new = models.CharField(max_length=100, null=True, blank=True)

    institution_type_old = models.PositiveIntegerField(null=True, blank=True)
    institution_type_new = models.PositiveIntegerField(null=True, blank=True)

    description_old = models.TextField(max_length=250, null=True, blank=True)
    description_new = models.TextField(max_length=250, null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.email} at {self.timestamp}"

class ProfessionLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    )

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='profession_log_actions')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='profession_logs')
    operation = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    organization_name_old = models.CharField(max_length=100, null=True, blank=True)
    organization_name_new = models.CharField(max_length=100, null=True, blank=True)

    department_old = models.CharField(max_length=100, null=True, blank=True)
    department_new = models.CharField(max_length=100, null=True, blank=True)

    designation_old = models.CharField(max_length=100, null=True, blank=True)
    designation_new = models.CharField(max_length=100, null=True, blank=True)

    from_year_old = models.PositiveIntegerField(null=True, blank=True)
    from_year_new = models.PositiveIntegerField(null=True, blank=True)

    to_year_old = models.PositiveIntegerField(null=True, blank=True)
    to_year_new = models.PositiveIntegerField(null=True, blank=True)

    current_old = models.BooleanField(null=True)
    current_new = models.BooleanField(null=True)

    profession_type_old = models.CharField(max_length=100, null=True, blank=True)
    profession_type_new = models.CharField(max_length=100, null=True, blank=True)

    profession_subtype_old = models.CharField(max_length=100, null=True, blank=True)
    profession_subtype_new = models.CharField(max_length=100, null=True, blank=True)

    custom_profession_type_old = models.CharField(max_length=100, null=True, blank=True)
    custom_profession_type_new = models.CharField(max_length=100, null=True, blank=True)

    custom_profession_subtype_old = models.CharField(max_length=100, null=True, blank=True)
    custom_profession_subtype_new = models.CharField(max_length=100, null=True, blank=True)

    location_old = models.CharField(max_length=100, null=True, blank=True)
    location_new = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.email} at {self.timestamp}"

class MaritalDetailsLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
    )

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='marital_log_actions')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marital_logs')
    operation = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    marital_status_old = models.PositiveIntegerField(null=True, blank=True)
    marital_status_new = models.PositiveIntegerField(null=True, blank=True)

    spouse_name_old = models.CharField(max_length=100, null=True, blank=True)
    spouse_name_new = models.CharField(max_length=100, null=True, blank=True)

    spouse_profession_old = models.CharField(max_length=100, null=True, blank=True)
    spouse_profession_new = models.CharField(max_length=100, null=True, blank=True)

    spouse_dob_old = models.DateField(null=True, blank=True)
    spouse_dob_new = models.DateField(null=True, blank=True)

    spouse_blood_group_old = models.PositiveIntegerField(null=True, blank=True)
    spouse_blood_group_new = models.PositiveIntegerField(null=True, blank=True)

    date_of_marriage_old = models.DateField(null=True, blank=True)
    date_of_marriage_new = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.email}"

class NextGenDetailsLog(models.Model):
    OPERATION_CHOICES = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    )

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='nextgen_log_actions')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nextgen_logs')
    operation = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    # Change-tracked fields
    name_old = models.CharField(max_length=100, null=True, blank=True)
    name_new = models.CharField(max_length=100, null=True, blank=True)

    relationship_old = models.PositiveIntegerField(null=True, blank=True)
    relationship_new = models.PositiveIntegerField(null=True, blank=True)

    sex_old = models.PositiveIntegerField(null=True, blank=True)
    sex_new = models.PositiveIntegerField(null=True, blank=True)

    dob_old = models.DateField(null=True, blank=True)
    dob_new = models.DateField(null=True, blank=True)

    profession_type_old = models.CharField(max_length=100, null=True, blank=True)
    profession_type_new = models.CharField(max_length=100, null=True, blank=True)

    custom_profession_type_old = models.CharField(max_length=100, null=True, blank=True)
    custom_profession_type_new = models.CharField(max_length=100, null=True, blank=True)

    blood_group_old = models.PositiveIntegerField(null=True, blank=True)
    blood_group_new = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.operation.capitalize()} by {self.performed_by} on {self.target_user.email} at {self.timestamp}"

    class Meta:
        ordering = ['-timestamp']


# audit_logs/models.py

class ImagesLog(models.Model):
    OPERATION_CHOICES = (
        ('upload', 'Upload'),
        ('delete', 'Delete'),
    )

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='image_log_actions')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='image_logs')
    operation = models.CharField(max_length=10, choices=OPERATION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    portrait_image_status = models.CharField(max_length=50, null=True, blank=True)
    family_image_status = models.CharField(max_length=50, null=True, blank=True)

    file_path = models.TextField(null=True, blank=True)  # ⬅️ Add this line

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.operation.title()} by {self.performed_by} for {self.target_user.email} at {self.timestamp}"
    
    
class RoleAssignmentLog(models.Model):
    ACTION_CHOICES = [
        ('promote', 'Promote'),
        ('demote', 'Demote'),
    ]

    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='role_changes_made')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='role_changes_received')
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    role_name = models.CharField(max_length=50)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.performed_by} {self.action}d {self.role_name} for {self.target_user}"
    
# Developed by Abid Hasan Anik