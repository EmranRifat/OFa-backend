from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse
from ..models import FieldConfiguration


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_field_configuration(request):
    """
    Get field validation configuration for a specific model
    Usage: GET /api/field-config/?model_name=FCCDetails
    """
    try:
        model_name = request.query_params.get('model_name')
        
        if not model_name:
            return JsonResponse({
                'status': 'failed',
                'status_code': 400,
                'message': 'model_name parameter is required',
                'data': []
            }, status=400)
        
        configurations = FieldConfiguration.objects.filter(
            model_name=model_name,
            is_active=True
        ).values(
            'field_name',
            'is_required'
        )
        
        # Simple format with just field_name and required
        field_list = []
        for config in configurations:
            field_list.append({
                'field_name': config['field_name'],
                'required': config['is_required']
            })
        
        return JsonResponse({
            'status': 'success',
            'status_code': 200,
            'message': f'Field configurations retrieved successfully for {model_name}',
            'model_name': model_name,
            'data': field_list
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'failed',
            'status_code': 500,
            'message': f'An error occurred: {str(e)}',
            'data': []
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])  # Temporarily allow without auth for testing
def get_all_model_configurations(request):
    """
    Get all available model configurations
    Usage: GET /api/field-config/
    """
    try:
        models = FieldConfiguration.objects.filter(
            is_active=True
        ).values_list('model_name', flat=True).distinct()
        
        # Format as array of objects with model_name key
        model_list = [{"model_name": model} for model in models]
        
        return JsonResponse({
            "status": "success",
            "status_code": 200,
            "message": "Available model configurations retrieved successfully",
            'data': model_list
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'failed',
            'status_code': 500,
            'message': f'An error occurred: {str(e)}',
            'data': []
        }, status=500)