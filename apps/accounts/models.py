import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserRole(models.TextChoices):
    ADMIN = 'ADMIN', _('Administrator')
    INVESTIGATOR = 'INVESTIGATOR', _('Investigator')
    OPERATOR = 'OPERATOR', _('CCTV Operator')


class User(AbstractUser):
    """
    Custom User model supporting UUID primary keys, role-based authorization,
    and institutional audit metadata for offline CCTV exam hall analytics.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_('email address'), unique=True)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.OPERATOR,
        db_index=True,
        help_text=_('Designates role and permissions across the analytics platform.'),
    )
    phone_number = models.CharField(max_length=30, blank=True, null=True)
    badge_number = models.CharField(max_length=50, blank=True, null=True, help_text=_('Staff / Investigator ID'))
    department = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-created_at']

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return f"{full_name or self.username} ({self.get_role_display()})"

    @property
    def is_admin_role(self) -> bool:
        return self.role == UserRole.ADMIN or self.is_superuser

    @property
    def is_investigator_role(self) -> bool:
        return self.role in [UserRole.ADMIN, UserRole.INVESTIGATOR] or self.is_superuser

    @property
    def is_operator_role(self) -> bool:
        return self.role in [UserRole.ADMIN, UserRole.OPERATOR] or self.is_superuser
