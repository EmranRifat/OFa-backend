from django.contrib.auth.models         import AbstractUser
from django.db                          import models
import uuid
from datetime                           import datetime
from django.utils                       import timezone
from django.utils.timezone              import get_current_timezone
from django.contrib.auth.models         import BaseUserManager
import random
from django.db.utils                    import IntegrityError
from django.utils.timezone              import now, timedelta

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, username=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)

        # Generate a random username if none is provided
        if not username:
            username = f"user{random.randint(1000, 9999)}"

        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, username=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        
        # Ensure batch_number has a value
        # if "batch_number" not in extra_fields or not extra_fields["batch_number"]:
        #     extra_fields["batch_number"] = f"batch-{random.randint(1000, 9999)}"

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        user = self.create_user(email, password, username, **extra_fields)
        
        # Assign 'Superuser' role
        superuser_role, created = Role.objects.get_or_create(name="Superuser")
        UserRole.objects.get_or_create(user=user, role=superuser_role)
        
        return user

class User(AbstractUser):
    profile_status_choices = (
        (0 , 'Incomplete'),
        (1 , 'Complete'),
    )
    
    uuid             = models.UUIDField(default= uuid.uuid4, editable=False, verbose_name='UUID' , unique=True)
    username         = models.CharField(max_length=50, unique=True)
    cadet_name       = models.CharField(max_length=50, blank=True, null=True)
    cadet_number     = models.CharField(max_length=50, blank=True, null=True , unique=True)
    email            = models.EmailField(unique=True)
    email_verified   = models.BooleanField(default=False)
    batch_number     = models.IntegerField(blank=True, null=True)
    profile_status   = models.IntegerField(choices=profile_status_choices, default=0)
    is_password_set  = models.BooleanField(default=False)
    created_at       = models.DateTimeField(default=timezone.now)
    updated_at       = models.DateTimeField(auto_now=False , null=True, blank=True)
    lock_profile     = models.BooleanField(default=False, verbose_name='Lock Profile')
    
    objects = CustomUserManager()  # Attach the custom manager

    USERNAME_FIELD          = 'email'  # Use email instead of username for authentication
    REQUIRED_FIELDS         = ['username']
    
    def get_profile_status_display(self):
        """
        Returns the human-readable label for profile_status.
        """
        return dict(self.profile_status_choices).get(self.profile_status, 'Unknown')
    
    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            self.created_at = current_time
        self.updated_at = current_time

        if not self.username:
            while True:
                temp_username = f"user{random.randint(100000, 999999)}"
                self.username = temp_username
                try:
                    super().save(*args, **kwargs)
                    break  # Exit loop if save is successful
                except IntegrityError:  # Handle UNIQUE constraint failure
                    continue  # Retry with a new username
        else:
            super().save(*args, **kwargs)
            
class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)  # e.g., Super Admin, Master Admin, Batch Admin
    slug = models.SlugField(max_length=50, unique=True ,  null=True ,blank =True)  # e.g., superadmin, admin, representative
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=False , null=True, blank=True)
    def __str__(self):
        return self.name

class UserRole(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name="roles")
    role        = models.ForeignKey(Role, on_delete=models.CASCADE)
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
    
    class Meta:
        unique_together = ('user', 'role')  # Prevent duplicate roles for the same user

    def __str__(self):
        return f"{self.user.username} - {self.role.name}"
    
class Permission(models.Model):
    name        = models.CharField(max_length=50, unique=True)  # e.g., Add Batch Admin, Add General User
    roles       = models.ManyToManyField(Role, related_name="permissions")
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name
    
def get_default_expiry_time():
    return timezone.now() + timedelta(minutes=10)
class VerificationCode(models.Model):
    user        = models.OneToOneField(User, on_delete=models.CASCADE, related_name='verification_code')
    code        = models.CharField(max_length=6)
    expiry_time = models.DateTimeField(default=get_default_expiry_time)  # Default expiry: 10 minutes
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
    
    def is_valid(self):
        """Check if the code is still valid (not expired)."""
        return timezone.now() <= self.expiry_time

    def __str__(self):
        return f"VerificationCode(user={self.user}, code={self.code}, expiry_time={self.expiry_time})"
    
class InviteToken(models.Model):
    token       = models.CharField(max_length=50, unique=True)
    email       = models.EmailField(unique=False)
    expire_at   = models.DateTimeField(auto_now=False , null=True, blank=True)
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)
    is_expired  = models.BooleanField(default=False)
    is_used     = models.BooleanField(default=False)
    is_reinvite = models.BooleanField(default=False, verbose_name='Is Reinvite')
    total_reinvite = models.IntegerField(default=0,verbose_name='Total Reinvite Count')

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        
        if self.expire_at is None:
            self.expire_at = current_time + timedelta(days=7)
            
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.token
    
class InviteLog(models.Model):
    from_user   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_invites')
    to_email    = models.EmailField()
    is_reinvite = models.BooleanField(default=False, verbose_name='Is Reinvite')
    role_name   = models.CharField(max_length=50 , null=True , blank=True)
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)

    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
    
    
class BulkInviteLog(models.Model):
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    file_name   = models.CharField(max_length=255)
    file_path   = models.CharField(max_length=512)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=False , null=True, blank=True)
    is_successful = models.BooleanField(default=False)
    is_deleted  = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs):
        tz = get_current_timezone()
        current_time = datetime.now(tz)
        if self.created_at is None:
            
            self.created_at = current_time
        self.updated_at = current_time
        super().save(*args, **kwargs)
        
    def __str__(self):
        return f"{self.file_name} by {self.uploaded_by} on {self.created_at}"
    
    
