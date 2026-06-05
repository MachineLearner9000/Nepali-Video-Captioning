import uuid
from django.db import models
from django.contrib.auth.models import User


class SourceVideo(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_DONE = "done"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_DONE, "Done"),
        (STATUS_FAILED, "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    youtube_url = models.URLField(max_length=512, unique=True)
    youtube_video_id = models.CharField(max_length=20, db_index=True)
    title = models.CharField(max_length=512, blank=True)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.title or self.youtube_url} [{self.status}]"


class VideoClip(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_video = models.ForeignKey(SourceVideo, on_delete=models.CASCADE, related_name="clips")

    start_time = models.FloatField()
    end_time = models.FloatField()
    duration = models.FloatField()
    scene_index = models.PositiveIntegerField()

    annotation_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_video", "scene_index"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(duration__gte=3.0) & models.Q(duration__lte=10.0),
                name="clip_duration_3_to_10"
            )
        ]

    @property
    def youtube_embed_url(self):
        vid = self.source_video.youtube_video_id
        start = int(self.start_time)
        end = int(self.end_time)
        return (
            f"https://www.youtube.com/embed/{vid}"
            f"?start={start}&end={end}&autoplay=1&rel=0&modestbranding=1"
        )

    @property
    def youtube_share_url(self):
        vid = self.source_video.youtube_video_id
        start = int(self.start_time)
        return f"https://youtu.be/{vid}?t={start}"

    def __str__(self):
        return f"Clip {self.scene_index} [{self.start_time:.2f}s–{self.end_time:.2f}s]"


class ProcessingJobLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_video = models.ForeignKey(SourceVideo, on_delete=models.CASCADE, related_name="logs")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    clips_found = models.PositiveIntegerField(default=0)
    clips_pruned = models.PositiveIntegerField(default=0)
    clips_saved = models.PositiveIntegerField(default=0)
    success = models.BooleanField(default=False)
    log_output = models.TextField(blank=True)

    def __str__(self):
        return f"Job {self.id} - {self.source_video}"
