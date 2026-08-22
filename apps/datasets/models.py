import os
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.models import TimeStampedUUIDModel


def dataset_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"datasets/{instance.code}_{uuid.uuid4().hex[:6]}{ext}"


class DatasetType(models.TextChoices):
    TRAINING = 'TRAINING', _('Model Training')
    VALIDATION = 'VALIDATION', _('Validation')
    TEST = 'TEST', _('Testing / Verification')
    BENCHMARK = 'BENCHMARK', _('Standard Benchmark')


class AnnotationFormat(models.TextChoices):
    COCO = 'COCO', _('MS COCO JSON')
    YOLO = 'YOLO', _('YOLO Text Format')
    PASCAL_VOC = 'PASCAL_VOC', _('Pascal VOC XML')
    CUSTOM_JSON = 'CUSTOM_JSON', _('Custom Platform JSON')


class Dataset(TimeStampedUUIDModel):
    """
    Manages offline datasets, ground-truth annotations, and benchmark footage
    for training and evaluating RF-DETR and SAM2 computer-vision models.
    """
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=60, unique=True, db_index=True)
    description = models.TextField(blank=True, default='')
    version = models.CharField(max_length=30, default='v1.0.0')
    dataset_type = models.CharField(
        max_length=20,
        choices=DatasetType.choices,
        default=DatasetType.BENCHMARK,
        db_index=True
    )
    annotation_format = models.CharField(
        max_length=20,
        choices=AnnotationFormat.choices,
        default=AnnotationFormat.COCO
    )
    file = models.FileField(
        upload_to=dataset_upload_path,
        blank=True,
        null=True,
        help_text=_("Offline dataset archive (.zip, .tar.gz, .json)")
    )
    file_size = models.BigIntegerField(default=0)
    sample_count = models.PositiveIntegerField(default=0, help_text=_("Number of frames / clips in dataset"))
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Class labels, train/val split ratios, sensor resolutions")
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_datasets'
    )

    class Meta:
        verbose_name = _('Dataset')
        verbose_name_plural = _('Datasets')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.version}) - {self.dataset_type}"

    def delete(self, *args, **kwargs):
        if self.file and os.path.isfile(self.file.path):
            try:
                os.remove(self.file.path)
            except OSError:
                pass
        super().delete(*args, **kwargs)
