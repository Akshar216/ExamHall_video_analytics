from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from apps.videos.models import Video, ExamHall, Camera
from apps.processing.models import ProcessingJob
from apps.detections.models import Detection


class IncidentType(models.TextChoices):
    MOBILE_PHONE = 'MOBILE_PHONE', _('Mobile Phone Detected')
    UNAUTHORIZED_OBJECT = 'UNAUTHORIZED_OBJECT', _('Unauthorized Object / Notes')
    ABNORMAL_MOVEMENT = 'ABNORMAL_MOVEMENT', _('Abnormal Candidate Movement')
    SUSPICIOUS_INTERACTION = 'SUSPICIOUS_INTERACTION', _('Suspicious Inter-Candidate Interaction')
    OTHER = 'OTHER', _('Other Examination Irregularity')


class IncidentSeverity(models.TextChoices):
    LOW = 'LOW', _('Low Risk')
    MEDIUM = 'MEDIUM', _('Medium Risk')
    HIGH = 'HIGH', _('High Risk')
    CRITICAL = 'CRITICAL', _('Critical Risk')


class IncidentStatus(models.TextChoices):
    NEW = 'NEW', _('New / Unreviewed')
    REVIEWING = 'REVIEWING', _('Under Investigation')
    CONFIRMED = 'CONFIRMED', _('Confirmed Violation')
    DISMISSED = 'DISMISSED', _('Dismissed / False Positive')
    RESOLVED = 'RESOLVED', _('Resolved / Action Taken')


class Incident(TimeStampedUUIDModel):
    """
    Represents an examination irregularity or suspicious event detected by AI analytics.
    Contains algorithmic risk score, timeline boundaries, severity classifications, and audit logs.
    """
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='incidents',
        help_text=_("Source CCTV footage")
    )
    processing_job = models.ForeignKey(
        ProcessingJob,
        on_delete=models.CASCADE,
        related_name='incidents',
        help_text=_("AI pipeline execution that detected this incident")
    )
    exam_hall = models.ForeignKey(
        ExamHall,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='incidents'
    )
    camera = models.ForeignKey(
        Camera,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='incidents'
    )
    incident_type = models.CharField(
        max_length=40,
        choices=IncidentType.choices,
        db_index=True
    )
    severity = models.CharField(
        max_length=20,
        choices=IncidentSeverity.choices,
        default=IncidentSeverity.LOW,
        db_index=True
    )
    risk_score = models.PositiveSmallIntegerField(
        default=0,
        db_index=True,
        help_text=_("Algorithmic composite risk score (0-100)")
    )
    start_timestamp = models.FloatField(
        default=0.0,
        db_index=True,
        help_text=_("Start time offset in video in seconds")
    )
    end_timestamp = models.FloatField(
        default=0.0,
        db_index=True,
        help_text=_("End time offset in video in seconds")
    )
    duration = models.FloatField(
        default=0.0,
        help_text=_("Duration of incident in seconds")
    )
    confidence = models.FloatField(
        default=0.0,
        help_text=_("AI Model confidence for this incident (0.00 - 1.00)")
    )
    description = models.TextField(
        help_text=_("Automated narrative explanation of suspicious activity")
    )
    status = models.CharField(
        max_length=20,
        choices=IncidentStatus.choices,
        default=IncidentStatus.NEW,
        db_index=True
    )
    reviewer_notes = models.TextField(
        blank=True,
        default='',
        help_text=_("Investigator notes, remarks, or justification")
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_incidents'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    primary_detection = models.ForeignKey(
        Detection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+'
    )
    related_detections = models.ManyToManyField(
        Detection,
        related_name='incidents',
        blank=True
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Context data: desk/seat numbers, device types, candidate tracking IDs")
    )

    class Meta:
        verbose_name = _('Incident')
        verbose_name_plural = _('Incidents')
        ordering = ['-risk_score', '-created_at']
        indexes = [
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['video', 'start_timestamp']),
            models.Index(fields=['exam_hall', 'incident_type']),
            models.Index(fields=['risk_score']),
        ]

    def __str__(self):
        return f"[{self.severity}] {self.incident_type} (Risk: {self.risk_score}) at {self.start_timestamp:.1f}s"
