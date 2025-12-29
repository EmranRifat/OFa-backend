# api_logging/models.py
from django.db                  import models
from django.conf                import settings
from core.settings              import AUTH_USER_MODEL
from django.utils               import timezone
class APILog(models.Model):
    method              = models.CharField(max_length=10)
    path                = models.CharField(max_length=200)
    request_body        = models.JSONField()
    response_status     = models.IntegerField()
    response_body       = models.JSONField()
    error_message       = models.TextField(null=True, blank=True)
    duration            = models.FloatField()
    timestamp           = models.DateTimeField(default=timezone.now)
    user                = models.ForeignKey(AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    ip_address          = models.GenericIPAddressField(null=True, blank=True)
    headers             = models.JSONField(null=True, blank=True)
    query_params        = models.JSONField(null=True, blank=True)
    user_agent          = models.CharField(max_length=255, null=True, blank=True)
    ip_address          = models.CharField(max_length=50 , null=True, blank=True)
    def __str__(self):
        return f"{self.method} {self.path} - {self.response_status}"


class ArchiveApiLog(models.Model):
    """Model to store archived API logs"""
    method              = models.CharField(max_length=10)
    path                = models.CharField(max_length=200)
    request_body        = models.JSONField()
    response_status     = models.IntegerField()
    response_body       = models.JSONField()
    error_message       = models.TextField(null=True, blank=True)
    duration            = models.FloatField()
    timestamp           = models.DateTimeField()
    user                = models.ForeignKey(AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    ip_address          = models.GenericIPAddressField(null=True, blank=True)
    headers             = models.JSONField(null=True, blank=True)
    query_params        = models.JSONField(null=True, blank=True)
    user_agent          = models.CharField(max_length=255, null=True, blank=True)
    
    # Additional fields for archive tracking
    original_id         = models.IntegerField()  # Original APILog ID
    archived_at         = models.DateTimeField(default=timezone.now)
    batch_number        = models.IntegerField()
    
    class Meta:
        db_table = 'archive_api_logs'
        indexes = [
            models.Index(fields=['batch_number']),
            models.Index(fields=['archived_at']),
            models.Index(fields=['original_id']),
        ]
    
    def __str__(self):
        return f"Archived: {self.method} {self.path} - Batch {self.batch_number}"


class ArchiveTracker(models.Model):
    """Model to track which ranges have been archived"""
    start_id            = models.IntegerField()
    end_id              = models.IntegerField()
    quantity            = models.IntegerField()
    batch_number        = models.IntegerField(unique=True)
    archived_at         = models.DateTimeField(default=timezone.now)
    archived_by         = models.ForeignKey(AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    total_records       = models.IntegerField(default=0)
    status              = models.CharField(
        max_length=20, 
        choices=[
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed')
        ],
        default='processing'
    )
    
    class Meta:
        db_table = 'archive_tracker'
        indexes = [
            models.Index(fields=['batch_number']),
            models.Index(fields=['start_id', 'end_id']),
            models.Index(fields=['status']),
        ]
        ordering = ['-batch_number']
    
    def __str__(self):
        return f"Batch {self.batch_number}: {self.start_id}-{self.end_id} ({self.status})"

# Developed By Abid Hasan Anik.