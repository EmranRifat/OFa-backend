import os
import re
import logging
from datetime import datetime
from pathlib import Path
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings

from audit_logs.models import ImagesLog  # Make sure the path is correct
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


def clean_email_for_path(email):
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', email)


def save_image_audit_copy(
    user_email,
    image_field,
    image_type,
    operation,
    performed_by_user=None,
    target_user=None
):
    """
    Save a copy of the image to: media/audit_log/images/{email}/{image_type}/
    Also creates an ImagesLog DB entry if performed_by_user and target_user are provided.

    Args:
        - user_email: the email of the user the image belongs to
        - image_field: image file (upload or existing)
        - image_type: 'portrait_images' or 'family_images'
        - operation: 'upload' or 'delete'
        - performed_by_user: the request.user who performed the action
        - target_user: the user whose image is affected
    """
    if not image_field:
        return None

    try:
        safe_email = clean_email_for_path(user_email)
        base_dir = Path(settings.MEDIA_ROOT) / "audit_log" / "images" / safe_email / image_type
        base_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_filename = Path(image_field.name).name or f"{image_type}_{timestamp}.jpg"
        filename = f"{operation}_{timestamp}_{original_filename}"
        file_path = base_dir / filename

        if hasattr(image_field, 'file'):  # upload
            default_storage.save(str(file_path), ContentFile(image_field.read()))
            image_status = 'uploaded'
        else:  # delete
            with open(image_field.path, 'rb') as f:
                default_storage.save(str(file_path), ContentFile(f.read()))
            image_status = 'deleted'

        logger.info(f"[Image Audit] {operation.title()} image saved for {user_email} → {file_path}")

        # Automatically insert into ImagesLog if users are provided
        if performed_by_user and target_user:
            portrait_status = image_status if image_type == 'portrait_images' else None
            family_status = image_status if image_type == 'family_images' else None

            ImagesLog.objects.create(
                performed_by=performed_by_user,
                target_user=target_user,
                operation=operation,
                description=f"{operation.title()} by {performed_by_user.email} for {target_user.email}",
                portrait_image_status=portrait_status,
                family_image_status=family_status,
                file_path=str(file_path)  # ✅ Save image file path here
            )

        return {
            "status": "success",
            "path": str(file_path),
            "operation": operation,
            "image_type": image_type,
            "timestamp": timestamp
        }

    except Exception as e:
        logger.warning(f"[Image Audit] Failed to save image for {user_email} ({image_type}): {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
