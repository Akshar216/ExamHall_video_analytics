import os
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from apps.videos.models import Video, ExamHall, Camera


def report_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"reports/{instance.report_number}_{uuid.uuid4().hex[:8]}{ext}"


class ReportFormat(models.TextChoices):
    PDF = 'PDF', _('PDF Audit Document')
    JSON = 'JSON', _('JSON Data Export')


class ReportStatus(models.TextChoices):
    PENDING = 'PENDING', _('Pending Generation')
    GENERATED = 'GENERATED', _('Generated')
    FAILED = 'FAILED', _('Failed')


class IncidentReport(TimeStampedUUIDModel):
    """
    Compiled incident report summarizing detected examination irregularities,
    severity distributions, and evidentiary records.
    """
    report_number = models.CharField(
        max_length=60,
        unique=True,
        db_index=True,
        help_text=_("Institutional report identifier, e.g. REP-20260816-001")
    )
    title = models.CharField(max_length=255, default="Examination Irregularity Assessment Report")
    video = models.ForeignKey(
        Video,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports'
    )
    exam_hall = models.ForeignKey(
        ExamHall,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports'
    )
    camera = models.ForeignKey(
        Camera,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports'
    )
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='generated_reports'
    )
    format = models.CharField(
        max_length=10,
        choices=ReportFormat.choices,
        default=ReportFormat.PDF
    )
    file = models.FileField(
        upload_to=report_upload_path,
        blank=True,
        null=True,
        help_text=_("Generated PDF or JSON report file stored offline")
    )
    status = models.CharField(
        max_length=20,
        choices=ReportStatus.choices,
        default=ReportStatus.PENDING,
        db_index=True
    )
    summary = models.TextField(
        blank=True,
        default='',
        help_text=_("Executive summary of examination integrity assessment")
    )
    metrics = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Aggregated statistics: total incidents, high/critical count, average risk")
    )
    filter_params = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Query filter parameters applied during report generation")
    )
    error_message = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = _('Incident Report')
        verbose_name_plural = _('Incident Reports')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.report_number} - {self.title} [{self.format}]"

    def delete(self, *args, **kwargs):
        if self.file and os.path.isfile(self.file.path):
            try:
                os.remove(self.file.path)
            except OSError:
                pass
        super().delete(*args, **kwargs)
