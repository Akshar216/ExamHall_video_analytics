import os
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from .validators import validate_video_file_extension, validate_video_file_size


def video_upload_path(instance, filename):
    """Generates offline storage path for uploaded CCTV footage."""
    ext = os.path.splitext(filename)[1].lower()
    return f"videos/{instance.id}/{uuid.uuid4().hex}{ext}"


class ExamHall(TimeStampedUUIDModel):
    """Represents an examination hall / room / auditorium."""
    code = models.CharField(max_length=50, unique=True, help_text=_("Unique hall code, e.g. HALL-A101"))
    name = models.CharField(max_length=150, help_text=_("Descriptive name of the hall"))
    building = models.CharField(max_length=150, blank=True, null=True)
    floor = models.IntegerField(default=1)
    capacity = models.PositiveIntegerField(default=50, help_text=_("Student seating capacity"))
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _('Exam Hall')
        verbose_name_plural = _('Exam Halls')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Camera(TimeStampedUUIDModel):
    """Represents a fixed CCTV camera mounted inside an examination hall."""
    exam_hall = models.ForeignKey(
        ExamHall,
        on_delete=models.CASCADE,
        related_name='cameras',
        help_text=_("The exam hall where this camera is located")
    )
    camera_code = models.CharField(max_length=50, unique=True, help_text=_("Unique identifier, e.g. CAM-AUD-01"))
    name = models.CharField(max_length=150, help_text=_("Camera position/angle name"))
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    stream_url = models.CharField(max_length=255, blank=True, null=True)
    location_description = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text=_("Specific viewpoint description, e.g., Front View Row A-E")
    )
    resolution = models.CharField(max_length=30, default="1920x1080")
    fps = models.FloatField(default=30.0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _('Camera')
        verbose_name_plural = _('Cameras')
        ordering = ['camera_code']

    def __str__(self):
        return f"{self.camera_code} ({self.exam_hall.code}) - {self.name}"


class VideoProcessingStatus(models.TextChoices):
    UPLOADED = 'UPLOADED', _('Uploaded')
    QUEUED = 'QUEUED', _('Queued')
    PROCESSING = 'PROCESSING', _('Processing')
    COMPLETED = 'COMPLETED', _('Completed')
    FAILED = 'FAILED', _('Failed')
    CANCELLED = 'CANCELLED', _('Cancelled')


class Video(TimeStampedUUIDModel):
    """
    Represents a CCTV video recording ingested for examination hall analytics.
    Stored locally on the filesystem for strictly offline operation.
    """
    original_filename = models.CharField(max_length=255)
    stored_file = models.FileField(
        upload_to=video_upload_path,
        validators=[validate_video_file_extension, validate_video_file_size],
        help_text=_("Offline local file path to raw CCTV footage")
    )
    file_size = models.BigIntegerField(default=0, help_text=_("File size in bytes"))
    file_type = models.CharField(max_length=50, default="video/mp4")
    duration = models.FloatField(default=0.0, help_text=_("Duration in seconds"))
    resolution = models.CharField(max_length=30, default="1920x1080")
    fps = models.FloatField(default=30.0)
    total_frames = models.IntegerField(default=0)

    camera = models.ForeignKey(
        Camera,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='videos'
    )
    exam_hall = models.ForeignKey(
        ExamHall,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='videos'
    )
    recording_date = models.DateTimeField(null=True, blank=True, help_text=_("Date and time CCTV was recorded"))
    upload_date = models.DateTimeField(auto_now_add=True, db_index=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_videos'
    )
    processing_status = models.CharField(
        max_length=20,
        choices=VideoProcessingStatus.choices,
        default=VideoProcessingStatus.UPLOADED,
        db_index=True
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Extensible metadata including video codecs, bitrates, audio tracks, and custom tags")
    )

    class Meta:
        verbose_name = _('Video')
        verbose_name_plural = _('Videos')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['processing_status', 'created_at']),
            models.Index(fields=['exam_hall', 'camera']),
        ]

    def __str__(self):
        return f"{self.original_filename} [{self.processing_status}]"

    def delete(self, *args, **kwargs):
        # Clean up stored video file from disk on deletion
        if self.stored_file and os.path.isfile(self.stored_file.path):
            try:
                os.remove(self.stored_file.path)
            except OSError:
                pass
        super().delete(*args, **kwargs)
