from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework import status
from ..models import FieldConfiguration
import re


class DynamicValidationService:
    
    @staticmethod
    def validate_model_data(model_name, data, exclude_fields=None):
        """
        Validate data based on field configurations
        Args:
            model_name: Name of the model to validate
            data: Dictionary of field data to validate
            exclude_fields: List of fields to exclude from validation
        Returns: 
            (is_valid: bool, errors: dict)
        """
        errors = {}
        exclude_fields = exclude_fields or []
        
        # Get field configurations for the model
        field_configs = FieldConfiguration.objects.filter(
            model_name=model_name,
            is_active=True
        ).exclude(field_name__in=exclude_fields)
        
        for config in field_configs:
            field_name = config.field_name
            field_value = data.get(field_name)
            
            # Check required fields
            if config.is_required:
                if field_value is None or field_value == '' or field_value == 'null':
                    errors[field_name] = f"{field_name.replace('_', ' ').title()} is required"
                    continue
            
            # Skip further validation if field is empty and not required
            if (field_value is None or field_value == '' or field_value == 'null') and not config.is_required:
                continue
                
            # Type-specific validations
            field_errors = DynamicValidationService._validate_field_type(config, field_value)
            if field_errors:
                errors[field_name] = field_errors
                continue
            
            # Length validations
            length_errors = DynamicValidationService._validate_field_length(config, field_value)
            if length_errors:
                errors[field_name] = length_errors
                continue
            
            # Regex validation
            regex_errors = DynamicValidationService._validate_field_regex(config, field_value)
            if regex_errors:
                errors[field_name] = regex_errors
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _validate_field_type(config, value):
        """Validate field based on its type"""
        if config.field_type == 'integer':
            try:
                int(value)
            except (ValueError, TypeError):
                return f"{config.field_name.replace('_', ' ').title()} must be a valid number"
        
        elif config.field_type == 'email':
            email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_regex, str(value)):
                return f"{config.field_name.replace('_', ' ').title()} must be a valid email address"
        
        elif config.field_type == 'url':
            url_regex = r'^https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.-])*(?:\?(?:[\w&=%.-])*)?(?:#(?:[\w-]*))?)?$'
            if not re.match(url_regex, str(value)):
                return f"{config.field_name.replace('_', ' ').title()} must be a valid URL"
        
        return None
    
    @staticmethod
    def _validate_field_length(config, value):
        """Validate field length constraints"""
        value_str = str(value) if value is not None else ""
        
        if config.min_length and len(value_str) < config.min_length:
            return f"{config.field_name.replace('_', ' ').title()} must be at least {config.min_length} characters long"
        
        if config.max_length and len(value_str) > config.max_length:
            return f"{config.field_name.replace('_', ' ').title()} must be no more than {config.max_length} characters long"
        
        return None
    
    @staticmethod
    def _validate_field_regex(config, value):
        """Validate field using custom regex"""
        if config.validation_regex:
            try:
                if not re.match(config.validation_regex, str(value)):
                    return f"{config.field_name.replace('_', ' ').title()} format is invalid"
            except re.error:
                return f"Invalid validation pattern for {config.field_name}"
        
        return None
    
    @staticmethod
    def create_error_response(errors, message="Validation failed"):
        """Create a standardized error response"""
        return Response({
            "status": "failed",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": message,
            "errors": errors
        }, status=status.HTTP_400_BAD_REQUEST)