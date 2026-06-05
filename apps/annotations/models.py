import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from apps.videos.models import VideoClip

HOLD_MINUTES = 20


class AnnotationTask(models.Model):
    STATUS_ASSIGNED = "assigned"
    STATUS_SUBMITTED = "submitted"
    STATUS_EXPIRED = "expired"
    STATUS_SKIPPED = "skipped"
    STATUS_FLAGGED = "flagged"
    STATUS_CHOICES = [
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_SUBMITTED, "Submitted"),
        (STATUS_EXPIRED, "Expired"),
        (STATUS_SKIPPED, "Skipped"),
        (STATUS_FLAGGED, "Flagged"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clip = models.ForeignKey(VideoClip, on_delete=models.CASCADE, related_name="tasks")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ASSIGNED)
    assigned_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)

    flag_reason = models.CharField(max_length=50, blank=True)
    flag_note = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
            models.Index(fields=["user", "status"]),
        ]

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=HOLD_MINUTES)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at and self.status == self.STATUS_ASSIGNED

    def __str__(self):
        return f"Task({self.user.username}, clip={self.clip_id}, {self.status})"


class Annotation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.OneToOneField(AnnotationTask, on_delete=models.CASCADE, related_name="annotation")
    clip = models.ForeignKey(VideoClip, on_delete=models.CASCADE, related_name="annotations")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="annotations")

    background_object = models.CharField(max_length=1000)
    subject = models.CharField(max_length=1000)
    action = models.CharField(max_length=1000)

    note = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["clip"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"Ann[{self.background_object}|{self.subject}|{self.action}]"


class LabelOption(models.Model):
    SLOT_BG_OBJ = "background_object"
    SLOT_SUBJECT = "subject"
    SLOT_ACTION = "action"
    SLOT_CHOICES = [
        (SLOT_BG_OBJ, "Background & Object"),
        (SLOT_SUBJECT, "Subject"),
        (SLOT_ACTION, "Action"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slot = models.CharField(max_length=30, choices=SLOT_CHOICES)
    value = models.CharField(max_length=100)
    value_np = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("slot", "value")]
        ordering = ["slot", "value"]

    def __str__(self):
        return f"{self.value} ({self.slot})"
