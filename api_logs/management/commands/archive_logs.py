from django.core.management.base import BaseCommand
from django.db import transaction
from datetime import datetime, timedelta
from django.utils import timezone
from api_logs.models import APILog, ArchiveApiLog, ArchiveTracker
from users.models import User


class Command(BaseCommand):
    help = 'Archive API logs in sequential batches'

    def add_arguments(self, parser):
        parser.add_argument(
            '--quantity',
            type=int,
            default=1000,
            help='Number of logs to archive (default: 1000, max: 1000)'
        )
        parser.add_argument(
            '--user-id',
            type=int,
            help='User ID for tracking who performed the archive'
        )

    def handle(self, *args, **options):
        quantity = min(options['quantity'], 1000)
        user_id = options.get('user_id')
        
        # Calculate cutoff date (30 days ago from today)
        cutoff_date = timezone.now() - timedelta(days=30)
        self.stdout.write(f'Archive cutoff date: {cutoff_date} (30 days ago)')
        
        try:
            user = None
            if user_id:
                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(f'User with ID {user_id} not found. Proceeding without user tracking.')
                    )
            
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
                
                self.stdout.write(f'Looking for logs starting from ID: {start_id}')
                
                # Check if there are logs to archive starting from start_id
                # Only archive logs older than 30 days
                logs_to_archive = APILog.objects.filter(
                    id__gte=start_id,
                    timestamp__lte=cutoff_date
                ).order_by('id')[:quantity]
                
                if not logs_to_archive:
                    # Check if there are newer logs blocking
                    newer_logs_count = APILog.objects.filter(
                        id__gte=start_id,
                        timestamp__gt=cutoff_date
                    ).count()
                    
                    message = f'No logs available to archive from ID {start_id} (older than 30 days)'
                    if newer_logs_count > 0:
                        message += f'. Found {newer_logs_count} logs newer than 30 days.'
                    
                    self.stdout.write(self.style.WARNING(message))
                    return
                
                # Get actual range based on available logs
                logs_list = list(logs_to_archive)
                actual_start_id = logs_list[0].id
                actual_end_id = logs_list[-1].id
                actual_quantity = len(logs_list)
                
                self.stdout.write(
                    f'Archiving batch {batch_number}: IDs {actual_start_id}-{actual_end_id} ({actual_quantity} logs)'
                )
                
                # Create tracker entry
                tracker = ArchiveTracker.objects.create(
                    start_id=actual_start_id,
                    end_id=actual_end_id,
                    quantity=actual_quantity,
                    batch_number=batch_number,
                    archived_by=user,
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
                        
                        if archived_count % 100 == 0:
                            self.stdout.write(f'Archived {archived_count} logs...')
                    
                    # Delete original logs
                    deleted_count = APILog.objects.filter(id__in=[log.id for log in logs_list]).delete()
                    
                    # Update tracker status
                    tracker.status = 'completed'
                    tracker.total_records = archived_count
                    tracker.save()
                    
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Successfully archived {archived_count} logs older than 30 days in batch {batch_number}'
                        )
                    )
                    self.stdout.write(f'Range: {actual_start_id}-{actual_end_id}')
                    self.stdout.write(f'Next expected start ID: {actual_end_id + 1}')
                    self.stdout.write(f'Cutoff date: {cutoff_date}')
                    
                except Exception as e:
                    # Update tracker status to failed
                    tracker.status = 'failed'
                    tracker.save()
                    raise e
                    
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error archiving logs: {str(e)}')
            )