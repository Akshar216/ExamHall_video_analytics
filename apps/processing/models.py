from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from apps.videos.models import Video


class JobStatus(models.TextChoices):
    QUEUED = 'QUEUED', _('Queued')
    PROCESSING = 'PROCESSING', _('Processing')
    COMPLETED = 'COMPLETED', _('Completed')
    FAILED = 'FAILED', _('Failed')
    CANCELLED = 'CANCELLED', _('Cancelled')


class ProcessingJob(TimeStampedUUIDModel):
    """
    Tracks lifecycle, progress, logs, and metrics of an AI video analysis pipeline execution.
    """
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='processing_jobs',
        help_text=_("Source CCTV video submitted for AI analytics")
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='requested_jobs'
    )
    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.QUEUED,
        db_index=True
    )
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    progress_percentage = models.PositiveSmallIntegerField(
        default=0,
        help_text=_("Completion percentage (0-100%)")
    )
    error_message = models.TextField(blank=True, default='')
    ai_engine_version = models.CharField(max_length=100, default='RF-DETR-SAM2-v2.4.0')
    processing_configuration = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Execution configuration parameters including thresholds, sensitivity, and ROIs")
    )
    execution_metrics = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Performance telemetry: FPS throughput, total frames analyzed, inference time")
    )
    logs = models.JSONField(
        default=list,
        blank=True,
        help_text=_("Timestamped execution logs for progress and debugging")
    )

    class Meta:
        verbose_name = _('Processing Job')
        verbose_name_plural = _('Processing Jobs')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['video', 'status']),
        ]

    def __str__(self):
        return f"Job {self.id} [{self.status}] - {self.video.original_filename}"

    def append_log(self, message: str, level: str = 'INFO'):
        """Appends a timestamped log entry."""
        from django.utils import timezone
        if not isinstance(self.logs, list):
            self.logs = []
        self.logs.append({
            'timestamp': timezone.now().isoformat(),
            'level': level,
            'message': message,
        })
