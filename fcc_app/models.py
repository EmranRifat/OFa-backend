from django.db                          import models
from users.models                       import User
from phonenumber_field.modelfields import PhoneNumberField
from datetime                           import datetime
from django.utils                       import timezone
from django.utils.timezone              import get_current_timezone
# from django.db.models.signals import post_migrate
# from django.dispatch import receiver
import re

class FCCDetails(models.Model):
    user            = models.OneToOneField(User, on_delete=models.CASCADE , related_name='fcc_details')
    cadet_name      = models.CharField(max_length=100, null=True, blank=True)
    cadet_number    = models.CharField(max_length=100 , unique=True , null=True, blank=True) 
    batch_number    = models.IntegerField(blank=True, null=True)
    house           = models.CharField(max_length=50, null=True, blank=True, verbose_name="House Name")
    is_alive        = models.BooleanField(default=True, verbose_name="Is Alive")
    from_year       = models.PositiveIntegerField(null=True, blank=True)
    to_year         = models.PositiveIntegerField(null=True, blank=True)
    created_at      = models.DateTimeField(default=timezone.now)
    updated_at      = models.DateTimeField(auto_now=False , null=True, blank=True)
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)
            

class PersonalDetails(models.Model):
    blood_group_choices = (
        (0 , 'A+'),
        (1 , 'A-'),
        (2 , 'B+'),
        (3 , 'B-'),
        (4 , 'AB+'),
        (5 , 'AB-'),
        (6 , 'O+'),
        (7 , 'O-'),
    )
    
    user                = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name           = models.CharField(max_length=100, null=True, blank=True)
    date_of_birth       = models.DateField(blank=True, null=True)
    cell                = PhoneNumberField(unique=True, verbose_name="Cell Phone" , null= True , blank=True)
    whatsapp            = PhoneNumberField(blank=True, null=True, verbose_name="WhatsApp Number")
    
    facebook            = models.URLField(blank=True, null=True)
    linkedin            = models.URLField(blank=True, null=True)
    instagram           = models.URLField(blank=True, null=True)
    twitter             = models.URLField(blank=True, null=True)
    telegram            = models.URLField(blank=True, null=True)
    
    website             = models.URLField(blank=True, null=True)
    social_media        = models.JSONField(blank=True, null=True)
    present_address     = models.TextField(blank=True, null=True)
    permanent_address   = models.TextField(blank=True, null=True)
    blood_group         = models.PositiveIntegerField(choices=blood_group_choices, blank=True, null=True)
    created_at          = models.DateTimeField(default=timezone.now)
    updated_at          = models.DateTimeField(auto_now=False , null=True, blank=True)
    
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)

class ProfessionType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            self.created_at = current_time
        self.updated_at = current_time
        
        # Ensure only one current education is set per user
        super().save(*args, **kwargs)

class ProfessionSubType(models.Model):
    profession_type = models.ForeignKey(ProfessionType, on_delete=models.CASCADE, related_name='profession_sub_types')
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            self.created_at = current_time
        self.updated_at = current_time
        
        # Ensure only one current education is set per user
        super().save(*args, **kwargs)
    
    class Meta:
        unique_together = ('profession_type', 'name')

    def __str__(self):
        return f"{self.profession_type.name} - {self.name}"

class Education(models.Model):
    INSTITUTION_CHOICES = (
        (0, 'school'),
        (1, 'high_school'),
        (2, 'undergrad'),
        (3, 'master'),
        (4, 'phd'),
        (5 , 'bachelor'),
        (6, 'others'),
    )
    
    user             = models.ForeignKey(User, on_delete=models.CASCADE)
    grade            = models.CharField(max_length=100 , null=True, blank=True)
    institution_type = models.PositiveIntegerField(choices=INSTITUTION_CHOICES , default=5)
    college_name    = models.CharField(max_length=100, null=True, blank=True)  # Basically the name of the institution .
    qualification   = models.CharField(max_length=100 , null=True, blank=True)
    subject         = models.CharField(max_length=100 , null=True, blank=True)
    passing_year    = models.PositiveIntegerField(blank=True, null=True)  # Allow null if currently studying
    current         = models.BooleanField(default=False)  # Indicates if this is the current educational status
    created_at      = models.DateTimeField(default=timezone.now)
    updated_at      = models.DateTimeField(auto_now=False, null=True, blank=True)
    description     = models.TextField(max_length=250, blank=True, null=True)
    is_deleted      = models.BooleanField(default=False)
    deleted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_educations')
    deleted_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            self.created_at = current_time
        self.updated_at = current_time
        
        # Ensure only one current education is set per user
        if self.current:
            Education.objects.filter(user=self.user, current=True).exclude(id=self.id).update(current=False)

        super().save(*args, **kwargs)
        

class Profession(models.Model):
    user             = models.ForeignKey(User, on_delete=models.CASCADE)
    organization_name = models.CharField(max_length=100, null=True, blank=True)
    
    profession_type = models.ForeignKey(ProfessionType, on_delete=models.SET_NULL, null=True, blank=True)
    profession_subtype = models.ForeignKey(ProfessionSubType, on_delete=models.SET_NULL, null=True, blank=True)

    # Option 2: If user typed something new
    custom_profession_type = models.CharField(max_length=100, blank=True, null=True)
    custom_profession_subtype = models.CharField(max_length=100, blank=True, null=True)
    
    department       = models.CharField(max_length=100, null=True, blank=True)
    designation      = models.CharField(max_length=100, null=True, blank=True)
    from_year        = models.PositiveIntegerField(null=True, blank=True)
    to_year          = models.PositiveIntegerField(blank=True, null=True)  # Allow null if currently working
    current          = models.BooleanField(default=False)  # Indicates if this is the current profession
    created_at       = models.DateTimeField(default=timezone.now)
    updated_at       = models.DateTimeField(auto_now=False, null=True, blank=True)
    is_deleted      = models.BooleanField(default=False)
    deleted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_professions')
    deleted_at = models.DateTimeField(null=True, blank=True)
    location        = models.CharField(max_length=100, blank=True, null=True)  # Optional location field

    def save(self, *args, **kwargs):
        # Ensure only one current
        if self.current:
            Profession.objects.filter(user=self.user, current=True).exclude(id=self.id).update(current=False)

        if self.custom_profession_type and not self.profession_type:
            obj, _ = ProfessionType.objects.get_or_create(name=self.custom_profession_type.strip())
            self.profession_type = obj
            self.custom_profession_type = None  # Optional: clear it
        
        # Handle created/updated
        tz = get_current_timezone()
        now = datetime.now(tz)
        if not self.created_at:
            self.created_at = now
        self.updated_at = now

        super().save(*args, **kwargs)
class Achievement(models.Model):
    user            = models.ForeignKey(User, on_delete=models.CASCADE)
    title           = models.CharField(max_length=100, null=True, blank=True)
    description     = models.TextField(null=True, blank=True)
    awards     = models.TextField(max_length=250 , null=True , blank=True)
    created_at              = models.DateTimeField(default=timezone.now)
    updated_at              = models.DateTimeField(auto_now=False , null=True, blank=True)
    is_deleted      = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)

class MaritalDetails(models.Model):
    
    marital_status_choices = (
        (0, 'Single'),
        (1, 'Married'),
        (2, 'Divorced'),
        (3, 'Widowed'),
        (4, 'Undisclosed'),
    )
    blood_group_choices = (
        (0 , 'A+'),
        (1 , 'A-'),
        (2 , 'B+'),
        (3 , 'B-'),
        (4 , 'AB+'),
        (5 , 'AB-'),
        (6 , 'O+'),
        (7 , 'O-'),
    )
    
    user                = models.OneToOneField(User, on_delete=models.CASCADE)
    marital_status      = models.PositiveIntegerField(choices=marital_status_choices , blank=True, null=True)
    spouse_name         = models.CharField(max_length=100, blank=True, null=True)
    spouse_dob          = models.DateField(blank=True, null=True)
    profession_type     = models.ForeignKey(ProfessionType, on_delete=models.SET_NULL, null=True, blank=True)
    profession_subtype  = models.ForeignKey(ProfessionSubType, on_delete=models.SET_NULL, null=True, blank=True)
    location       = models.CharField(max_length=100, blank=True, null=True)
    custom_profession_type  = models.CharField(max_length=100, blank=True, null=True)
    custom_profession_subtype = models.CharField(max_length=100, blank=True, null=True)
    spouse_blood_group      = models.PositiveIntegerField(choices=blood_group_choices, blank=True, null=True)
    created_at              = models.DateTimeField(default=timezone.now)
    updated_at              = models.DateTimeField(auto_now=False , null=True, blank=True)
    date_of_marriage        = models.DateField(blank=True, null=True)
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)
            
    def get_spouse_blood_group_display(self):
        # This method will return the blood group as a string based on the stored value
        return dict(self.blood_group_choices).get(self.spouse_blood_group, "Unknown")

class NextGenDetails(models.Model):
    gen_sex_choices = (
        (0 , "Male"),
        (1 , "Female"),
        (2 , "Other"),
    )
    blood_group_choices = (
        (0 , 'A+'),
        (1 , 'A-'),
        (2 , 'B+'),
        (3 , 'B-'),
        (4 , 'AB+'),
        (5 , 'AB-'),
        (6 , 'O+'),
        (7 , 'O-'),
    )
    
    relationship_choices = (
        (0, 'Children'),
        (1, 'Grandchildren'),
    )
    
    
    user                    = models.ForeignKey(User, on_delete=models.CASCADE)
    relationship            = models.PositiveIntegerField(choices=relationship_choices, blank=True, null=True)
    name                    = models.CharField(max_length=100, null=True, blank=True)
    sex                     = models.PositiveIntegerField(choices= gen_sex_choices , blank=True, null=True)
    dob                     = models.DateField(null=True, blank=True)
    profession_type         = models.ForeignKey(ProfessionType, on_delete=models.SET_NULL, null=True, blank=True)
    profession_subtype      = models.ForeignKey(ProfessionSubType, on_delete=models.SET_NULL, null=True, blank=True)
    location            = models.CharField(max_length=100, blank=True, null=True)
    custom_profession_type  = models.CharField(max_length=100, blank=True, null=True)
    custom_profession_subtype = models.CharField(max_length=100, blank=True, null=True)
    blood_group             = models.PositiveIntegerField(choices=blood_group_choices, blank=True, null=True)
    created_at              = models.DateTimeField(default=timezone.now)
    updated_at              = models.DateTimeField(auto_now=False , null=True, blank=True)
    is_deleted              = models.BooleanField(default=False)
    deleted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_next_gen_details')
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)


def user_directory_path(instance, filename):
    # Extract the file extension
    ext = filename.split('.')[-1]
    # Create a unique file name with timestamp
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f"{timestamp}_{filename}"
    # Sanitize the email to create a safe folder name
    sanitized_email = re.sub(r'[^a-zA-Z0-9]', '_', instance.user.email)
    # Save images in static/user_images/<sanitized_email>/
    return f'static/user_images/{sanitized_email}/{filename}'

class Images(models.Model):
    user                = models.OneToOneField(User, on_delete=models.CASCADE)
    portrait_image      = models.ImageField(upload_to=user_directory_path , null=True, blank=True)
    family_image        = models.ImageField(upload_to=user_directory_path , null=True, blank=True)
    created_at          = models.DateTimeField(default=timezone.now)
    updated_at          = models.DateTimeField(auto_now=False , null=True, blank=True)
    
    def save(self, *args, **kwargs):
            tz = get_current_timezone()
            current_time = datetime.now(tz)
            if self.created_at is None:
                
                self.created_at = current_time
            self.updated_at = current_time
            super().save(*args, **kwargs)
            
class FCCHouseNames(models.Model):
    
    house_name  = models.CharField(max_length=50 , null=True, blank=True , unique=True)
    house_color = models.CharField(max_length=50, null=True, blank=True , unique=True)
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
        
class EmailLog(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_logs', null=True, blank=True)
    email       = models.EmailField()
    subject     = models.CharField(max_length=255)
    body        = models.TextField()
    sent_at     = models.DateTimeField(default=timezone.now)
    status      = models.CharField(max_length=50, choices=[('sent', 'Sent'), ('failed', 'Failed')], default='sent')
    error       = models.TextField(null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.sent_at is None:
            self.sent_at = current_time
        super().save(*args, **kwargs)

    def __str__(self):
        return f"EmailLog(email={self.email}, subject={self.subject}, status={self.status})"


class FieldConfiguration(models.Model):
    MODEL_CHOICES = (
        ('FCCDetails', 'FCC Details'),
        ('PersonalDetails', 'Personal Details'),
        ('Education', 'Education'),
        ('Profession', 'Profession'),
        ('Achievement', 'Achievement'),
        ('MaritalDetails', 'Marital Details'),
        ('NextGenDetails', 'Next Generation Details'),
        ('Images', 'Images'),
    )
    
    FIELD_TYPE_CHOICES = (
        ('char', 'Character Field'),
        ('text', 'Text Field'),
        ('integer', 'Integer Field'),
        ('boolean', 'Boolean Field'),
        ('date', 'Date Field'),
        ('datetime', 'DateTime Field'),
        ('email', 'Email Field'),
        ('url', 'URL Field'),
        ('phone', 'Phone Field'),
    )
    
    model_name = models.CharField(max_length=100, choices=MODEL_CHOICES, help_text="Select the model")
    field_name = models.CharField(max_length=100, help_text="Field name in the model")
    field_type = models.CharField(max_length=20, choices=FIELD_TYPE_CHOICES)
    is_required = models.BooleanField(default=False, help_text="Is this field required?")
    is_active = models.BooleanField(default=True, help_text="Is this field active/visible?")
    help_text = models.TextField(blank=True, null=True, help_text="Help text for frontend")
    validation_regex = models.CharField(max_length=500, blank=True, null=True, help_text="Custom regex validation")
    min_length = models.IntegerField(blank=True, null=True, help_text="Minimum length for text fields")
    max_length = models.IntegerField(blank=True, null=True, help_text="Maximum length for text fields")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('model_name', 'field_name')
        verbose_name = "Field Configuration"
        verbose_name_plural = "Field Configurations"
    
    def __str__(self):
        return f"{self.model_name}.{self.field_name} ({'Required' if self.is_required else 'Optional'})"

# Developed by Abid Hasan Anik