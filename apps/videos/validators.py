import os
from django.core.exceptions import ValidationError
from django.conf import settings

ALLOWED_VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']


def validate_video_file_extension(value):
    """Validates that uploaded file has an approved video extension."""
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Allowed extensions are: {', '.join(ALLOWED_VIDEO_EXTENSIONS)}"
        )


def validate_video_file_size(value):
    """Validates that uploaded file does not exceed max configured upload size."""
    max_size_bytes = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 2048) * 1024 * 1024
    if value.size > max_size_bytes:
        max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 2048)
        raise ValidationError(
            f"File size exceeds the maximum allowed limit of {max_mb} MB."
        )
