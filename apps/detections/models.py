from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from apps.videos.models import Video
from apps.processing.models import ProcessingJob


class DetectionType(models.TextChoices):
    PERSON = 'PERSON', _('Person')
    MOBILE_PHONE = 'MOBILE_PHONE', _('Mobile Phone')
    UNAUTHORIZED_OBJECT = 'UNAUTHORIZED_OBJECT', _('Unauthorized Object')
    ABNORMAL_MOVEMENT = 'ABNORMAL_MOVEMENT', _('Abnormal Movement')
    SUSPICIOUS_INTERACTION = 'SUSPICIOUS_INTERACTION', _('Suspicious Interaction')
    OTHER = 'OTHER', _('Other Irregularity')


class Detection(TimeStampedUUIDModel):
    """
    Individual AI detection logged from a video frame.
    Stores bounding box coordinates, confidence, temporal timestamps, and tracking identities.
    """
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='detections',
        help_text=_("Video where detection occurred")
    )
    processing_job = models.ForeignKey(
        ProcessingJob,
        on_delete=models.CASCADE,
        related_name='detections',
        help_text=_("Job that generated this detection")
    )
    detection_type = models.CharField(
        max_length=40,
        choices=DetectionType.choices,
        default=DetectionType.PERSON,
        db_index=True
    )
    confidence = models.FloatField(
        default=0.0,
        db_index=True,
        help_text=_("Model prediction confidence (0.00 - 1.00)")
    )
    timestamp_seconds = models.FloatField(
        default=0.0,
        db_index=True,
        help_text=_("Temporal offset in video in seconds")
    )
    frame_number = models.IntegerField(default=0, db_index=True)
    bounding_box = models.JSONField(
        default=dict,
        help_text=_("Bounding box coordinates: {x, y, width, height}")
    )
    tracking_id = models.CharField(
        max_length=50,
        blank=True,
        default='',
        db_index=True,
        help_text=_("Multi-object tracking identifier (e.g. TRK-P01)")
    )
    roi_label = models.CharField(
        max_length=100,
        blank=True,
        default='',
        db_index=True,
        help_text=_("Associated Region of Interest / Seat location label")
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Detailed telemetry: SAM2 mask polygon, posture, pose angles, optical flow vectors")
    )

    class Meta:
        verbose_name = _('Detection')
        verbose_name_plural = _('Detections')
        ordering = ['timestamp_seconds', 'frame_number']
        indexes = [
            models.Index(fields=['video', 'timestamp_seconds']),
            models.Index(fields=['detection_type', 'confidence']),
            models.Index(fields=['processing_job', 'detection_type']),
        ]

    def __str__(self):
        return f"{self.detection_type} ({self.confidence*100:.1f}%) at {self.timestamp_seconds:.2f}s"
