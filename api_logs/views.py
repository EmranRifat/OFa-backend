from django.shortcuts import render
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import json
from datetime import datetime, timedelta
from django.utils import timezone
from .models import APILog, ArchiveApiLog, ArchiveTracker

# Create your views here.

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def archive_api_logs(request):

    try:
        data = request.data
        quantity = min(int(data.get('quantity', 1000)), 1000)  # Default 1000, max 1000
        
        # Calculate cutoff date (30 days ago from today)
        cutoff_date = timezone.now() - timedelta(days=30)
        
        with transaction.atomic():
            # Get the next batch number and range
            last_tracker = ArchiveTracker.objects.filter(
                status='completed'
            ).order_by('-batch_number').first()
            
            if last_tracker:
                start_id = last_tracker.end_id + 1
                batch_number = last_tracker.batch_number + 1
            else:
                # First batch
                start_id = 1
                batch_number = 1
            
            # Check if there are logs to archive starting from start_id
            # Only archive logs older than 30 days
            logs_to_archive = APILog.objects.filter(
                id__gte=start_id,
                timestamp__lte=cutoff_date
            ).order_by('id')[:quantity]
            
            if not logs_to_archive:
                # Check if there are any logs newer than cutoff date that are blocking
                newer_logs_count = APILog.objects.filter(
                    id__gte=start_id,
                    timestamp__gt=cutoff_date
                ).count()
                
                message = 'No logs available to archive from the next sequence'
                if newer_logs_count > 0:
                    message += f'. Found {newer_logs_count} logs newer than 30 days that cannot be archived yet.'
                
                return Response({
                    'success': False,
                    'message': message,
                    'next_expected_start_id': start_id,
                    'cutoff_date': cutoff_date.isoformat(),
                    'newer_logs_blocking': newer_logs_count
                }, status=status.HTTP_200_OK)
            
            # Get actual range based on available logs
            logs_list = list(logs_to_archive)
            actual_start_id = logs_list[0].id
            actual_end_id = logs_list[-1].id
            actual_quantity = len(logs_list)
            
            # Create tracker entry
            tracker = ArchiveTracker.objects.create(
                start_id=actual_start_id,
                end_id=actual_end_id,
                quantity=actual_quantity,
                batch_number=batch_number,
                archived_by=request.user,
                total_records=actual_quantity,
                status='processing'
            )
            
            try:
                # Archive the logs
                archived_count = 0
                for log in logs_list:
                    ArchiveApiLog.objects.create(
                        method=log.method,
                        path=log.path,
                        request_body=log.request_body,
                        response_status=log.response_status,
                        response_body=log.response_body,
                        error_message=log.error_message,
                        duration=log.duration,
                        timestamp=log.timestamp,
                        user=log.user,
                        ip_address=log.ip_address,
                        headers=log.headers,
                        query_params=log.query_params,
                        user_agent=log.user_agent,
                        original_id=log.id,
                        batch_number=batch_number
                    )
                    archived_count += 1
                
                # Delete original logs
                APILog.objects.filter(id__in=[log.id for log in logs_list]).delete()
                
                # Update tracker status
                tracker.status = 'completed'
                tracker.total_records = archived_count
                tracker.save()
                
                return Response({
                    'success': True,
                    'message': f'Successfully archived {archived_count} logs older than 30 days',
                    'batch_number': batch_number,
                    'range': f'{actual_start_id}-{actual_end_id}',
                    'archived_count': archived_count,
                    'next_expected_start_id': actual_end_id + 1,
                    'cutoff_date': cutoff_date.isoformat(),
                    'archived_logs_older_than': '30 days'
                }, status=status.HTTP_200_OK)
                
            except Exception as e:
                # Update tracker status to failed
                tracker.status = 'failed'
                tracker.save()
                raise e
                
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error archiving logs: {str(e)}',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def archive_status(request):
    """
    Get archive status and history
    
    GET /api/archive-status/
    """
    try:
        trackers = ArchiveTracker.objects.all()[:20]  # Last 20 batches
        
        tracker_data = []
        for tracker in trackers:
            tracker_data.append({
                'batch_number': tracker.batch_number,
                'range': f'{tracker.start_id}-{tracker.end_id}',
                'quantity': tracker.quantity,
                'total_records': tracker.total_records,
                'status': tracker.status,
                'archived_at': tracker.archived_at,
                'archived_by': tracker.archived_by.username if tracker.archived_by else None
            })
        
        # Get next expected start ID
        last_completed = ArchiveTracker.objects.filter(
            status='completed'
        ).order_by('-batch_number').first()
        
        next_start_id = last_completed.end_id + 1 if last_completed else 1
        
        # Calculate cutoff date (30 days ago from today)
        cutoff_date = timezone.now() - timedelta(days=30)
        
        # Count available logs for next batch (only logs older than 30 days)
        available_logs_count = APILog.objects.filter(
            id__gte=next_start_id,
            timestamp__lte=cutoff_date
        ).count()
        
        # Count logs that are too new to archive
        newer_logs_count = APILog.objects.filter(
            id__gte=next_start_id,
            timestamp__gt=cutoff_date
        ).count()
        
        return Response({
            'success': True,
            'archive_history': tracker_data,
            'next_expected_start_id': next_start_id,
            'available_logs_for_next_batch': available_logs_count,
            'newer_logs_not_eligible': newer_logs_count,
            'total_archived_batches': ArchiveTracker.objects.filter(status='completed').count(),
            'cutoff_date': cutoff_date.isoformat(),
            'archive_policy': 'Only logs older than 30 days are eligible for archiving'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error getting archive status: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
