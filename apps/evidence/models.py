import os
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel
from apps.videos.models import Video
from apps.incidents.models import Incident


def evidence_clip_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or '.mp4'
    return f"evidence_clips/{instance.incident_id}/{uuid.uuid4().hex}{ext}"


class EvidenceStatus(models.TextChoices):
    QUEUED = 'QUEUED', _('Queued')
    PROCESSING = 'PROCESSING', _('Processing')
    COMPLETED = 'COMPLETED', _('Completed')
    FAILED = 'FAILED', _('Failed')


class EvidenceClip(TimeStampedUUIDModel):
    """
    Sub-clip excerpt extracted around an incident for legal and institutional proof.
    Includes pre-roll and post-roll temporal padding.
    """
    incident = models.OneToOneField(
        Incident,
        on_delete=models.CASCADE,
        related_name='evidence_clip',
        help_text=_("Associated examination irregularity incident")
    )
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='evidence_clips'
    )
    start_time = models.FloatField(help_text=_("Clip start timestamp in seconds"))
    end_time = models.FloatField(help_text=_("Clip end timestamp in seconds"))
    duration = models.FloatField(help_text=_("Total clip duration in seconds"))
    clip_file = models.FileField(
        upload_to=evidence_clip_upload_path,
        blank=True,
        null=True,
        help_text=_("Extracted MP4 evidence clip file stored offline")
    )
    file_size = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=EvidenceStatus.choices,
        default=EvidenceStatus.QUEUED,
        db_index=True
    )
    error_message = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = _('Evidence Clip')
        verbose_name_plural = _('Evidence Clips')
        ordering = ['-created_at']

    def __str__(self):
        return f"Evidence for Incident {self.incident_id} [{self.status}]"

    def delete(self, *args, **kwargs):
        if self.clip_file and os.path.isfile(self.clip_file.path):
            try:
                os.remove(self.clip_file.path)
            except OSError:
                pass
        super().delete(*args, **kwargs)
