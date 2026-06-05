from django.contrib import admin
from .models import SourceVideo, VideoClip, ProcessingJobLog


@admin.register(SourceVideo)
class SourceVideoAdmin(admin.ModelAdmin):
    list_display = ["title", "youtube_video_id", "status", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["title", "youtube_url"]


@admin.register(VideoClip)
class VideoClipAdmin(admin.ModelAdmin):
    list_display = ["source_video", "scene_index", "duration", "annotation_count", "is_active"]
    list_filter = ["is_active", "source_video"]


@admin.register(ProcessingJobLog)
class ProcessingJobLogAdmin(admin.ModelAdmin):
    list_display = ["source_video", "success", "clips_saved", "started_at"]
    list_filter = ["success"]
