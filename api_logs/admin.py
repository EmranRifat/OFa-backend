
from django.forms import ValidationError
from django.utils                   import timezone
from django.contrib                 import admin
from django.db.models               import F
from django.utils.html              import format_html
import json
from django.utils.safestring        import mark_safe
from django.db.models import Sum
from django.utils.html import format_html, mark_safe
from django.contrib import admin
import json
from django.utils.timezone import localtime
import pytz
from api_logs.models import APILog, ArchiveApiLog, ArchiveTracker
class APILogAdmin(admin.ModelAdmin):
    list_display        = ('method', 'path', 'formatted_response_status', 'formatted_user', 'ip_address', 'formatted_timestamp')
    list_filter         = ('method', 'response_status', 'user')
    search_fields       = ('method', 'path', 'ip_address')
    readonly_fields     = ('method', 'path', 'formatted_request_body', 'formatted_response_body', 'response_status', 
                       'error_message', 'duration', 'timestamp', 'user', 'ip_address', 'headers', 'query_params', 
                       'user_agent', 'formatted_duration')
    exclude             = ('request_body', 'response_body')

    def formatted_response_status(self, obj):
        if 200 <= obj.response_status < 300:
            color = 'green'  # Success codes
        elif 300 <= obj.response_status < 400:
            color = 'goldenrod'  # Redirection codes
        elif 400 <= obj.response_status < 500:
            color = 'red'  # Client errors
        elif 500 <= obj.response_status:
            color = 'darkred'  # Server errors
        return format_html('<span style="color: {};">{}</span>', color, obj.response_status)

    def formatted_duration(self, obj):
        duration_seconds = obj.duration / 1000.0
        return format_html('{}s', round(duration_seconds, 2))

    def formatted_user(self, obj):
        return format_html('<span style="color: #333399;">{}</span>', obj.user.email if obj.user else "Anonymous")

    def formatted_request_body(self, obj):
        try:
            json_data = json.loads(obj.request_body)
            pretty_json = json.dumps(json_data, indent=4)
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5; padding: 10px; border-radius: 5px; border: 1px solid #444;">{pretty_json}</pre>')
        except json.JSONDecodeError:
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5;">{obj.request_body}</pre>')

    def formatted_response_body(self, obj):
        try:
            json_data = json.loads(obj.response_body)
            pretty_json = json.dumps(json_data, indent=4)
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5; padding: 10px; border-radius: 5px; border: 1px solid #444;">{pretty_json}</pre>')
        except json.JSONDecodeError:
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5;">{obj.response_body}</pre>')

    def formatted_timestamp(self, obj):
        # Convert to Bangladesh time zone (UTC+6)
        bd_time = localtime(obj.timestamp, pytz.timezone('Asia/Dhaka'))
        return bd_time.strftime('%Y-%m-%d %H:%M:%S.%f')

    formatted_timestamp.short_description       = 'Timestamp (BD Time)'
    formatted_request_body.short_description    = 'Request Body'
    formatted_response_body.short_description   = 'Response Body'
    formatted_user.short_description            = 'User'
    formatted_duration.short_description        = 'Duration'
    formatted_response_status.short_description = 'Response Status'
    formatted_timestamp.short_description       = 'Timestamp (ms)'

admin.site.register(APILog, APILogAdmin)


@admin.register(ArchiveApiLog)
class ArchiveApiLogAdmin(admin.ModelAdmin):
    list_display = ('method', 'path', 'formatted_response_status', 'batch_number', 'original_id', 'formatted_archived_at')
    list_filter = ('method', 'response_status', 'batch_number', 'archived_at')
    search_fields = ('method', 'path', 'original_id', 'batch_number')
    readonly_fields = ('method', 'path', 'formatted_request_body', 'formatted_response_body', 'response_status', 
                       'error_message', 'duration', 'timestamp', 'user', 'ip_address', 'headers', 'query_params', 
                       'user_agent', 'original_id', 'archived_at', 'batch_number')
    exclude = ('request_body', 'response_body')
    
    def formatted_response_status(self, obj):
        if 200 <= obj.response_status < 300:
            color = 'green'
        elif 300 <= obj.response_status < 400:
            color = 'goldenrod'
        elif 400 <= obj.response_status < 500:
            color = 'red'
        elif 500 <= obj.response_status:
            color = 'darkred'
        return format_html('<span style="color: {};">{}</span>', color, obj.response_status)
    
    def formatted_request_body(self, obj):
        try:
            json_data = json.loads(obj.request_body)
            pretty_json = json.dumps(json_data, indent=4)
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5; padding: 10px; border-radius: 5px; border: 1px solid #444;">{pretty_json}</pre>')
        except json.JSONDecodeError:
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5;">{obj.request_body}</pre>')

    def formatted_response_body(self, obj):
        try:
            json_data = json.loads(obj.response_body)
            pretty_json = json.dumps(json_data, indent=4)
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5; padding: 10px; border-radius: 5px; border: 1px solid #444;">{pretty_json}</pre>')
        except json.JSONDecodeError:
            return mark_safe(f'<pre style="background-color: #333; color: #f5f5f5;">{obj.response_body}</pre>')

    def formatted_archived_at(self, obj):
        bd_time = localtime(obj.archived_at, pytz.timezone('Asia/Dhaka'))
        return bd_time.strftime('%Y-%m-%d %H:%M:%S.%f')
    
    formatted_response_status.short_description = 'Response Status'
    formatted_request_body.short_description = 'Request Body'
    formatted_response_body.short_description = 'Response Body'
    formatted_archived_at.short_description = 'Archived At (BD Time)'


@admin.register(ArchiveTracker)
class ArchiveTrackerAdmin(admin.ModelAdmin):
    list_display = ('batch_number', 'range_display', 'quantity', 'total_records', 'status', 'formatted_archived_at', 'archived_by')
    list_filter = ('status', 'archived_at', 'archived_by')
    search_fields = ('batch_number', 'start_id', 'end_id')
    readonly_fields = ('batch_number', 'start_id', 'end_id', 'quantity', 'total_records', 'archived_at', 'archived_by', 'status')
    
    def range_display(self, obj):
        return f"{obj.start_id}-{obj.end_id}"
    
    def formatted_archived_at(self, obj):
        bd_time = localtime(obj.archived_at, pytz.timezone('Asia/Dhaka'))
        return bd_time.strftime('%Y-%m-%d %H:%M:%S')
    
    range_display.short_description = 'ID Range'
    formatted_archived_at.short_description = 'Archived At (BD Time)'