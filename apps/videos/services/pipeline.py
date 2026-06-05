import logging
import re
from django.utils import timezone
from django.db import transaction

from apps.videos.models import SourceVideo, VideoClip, ProcessingJobLog
from .downloader import download_video, delete_video
from .scene_detector import detect_scenes

logger = logging.getLogger(__name__)


def extract_youtube_id(url: str) -> str:
    """Extract video ID from various YouTube URL formats."""
    patterns = [
        r"youtu\.be/([A-Za-z0-9_-]{11})",
        r"youtube\.com/watch\?v=([A-Za-z0-9_-]{11})",
        r"youtube\.com/embed/([A-Za-z0-9_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    raise ValueError(f"Cannot extract YouTube ID from: {url}")


def process_next_pending_video():
    """
    Pick the oldest pending video, process it, save clips, clean up.
    Called by APScheduler. Processes ONE video per invocation.
    """
    with transaction.atomic():
        video = (
            SourceVideo.objects
            .select_for_update(skip_locked=True)
            .filter(status=SourceVideo.STATUS_PENDING)
            .order_by("created_at")
            .first()
        )
        if not video:
            logger.info("No pending videos to process.")
            return

        video.status = SourceVideo.STATUS_PROCESSING
        video.save(update_fields=["status"])

    log = ProcessingJobLog.objects.create(source_video=video)
    video_path = None

    try:
        logger.info(f"Processing video: {video.youtube_url}")

        youtube_id = extract_youtube_id(video.youtube_url)
        logger.info(f"Downloading video from YouTube (ID: {youtube_id}). This may take a few minutes...")
        video_path, title = download_video(video.youtube_url, youtube_id)
        logger.info(f"Download complete! Title: '{title}'.")

        if title and not video.title:
            video.title = title[:512]

        logger.info("Starting scene detection (PySceneDetect). This step is CPU intensive and takes time...")
        clips_data = detect_scenes(video_path)
        logger.info(f"Scene detection complete! Found {len(clips_data)} valid clips.")
        saved_count = 0

        clip_objects = []
        for c in clips_data:
            clip_objects.append(VideoClip(
                source_video=video,
                start_time=c["start_time"],
                end_time=c["end_time"],
                duration=c["duration"],
                scene_index=c["scene_index"],
                is_active=True,
            ))
            saved_count += 1

        VideoClip.objects.bulk_create(clip_objects)

        video.status = SourceVideo.STATUS_DONE
        video.processed_at = timezone.now()
        video.save(update_fields=["status", "processed_at", "title"])

        log.clips_found = len(clips_data)
        log.clips_saved = saved_count
        log.success = True

        logger.info(f"Done: {saved_count} clips saved.")

    except Exception as e:
        logger.exception(f"Pipeline failed for {video.youtube_url}")
        video.status = SourceVideo.STATUS_FAILED
        video.error_message = str(e)
        video.save(update_fields=["status", "error_message"])
        log.log_output = str(e)

    finally:
        if video_path:
            delete_video(video_path)

        log.finished_at = timezone.now()
        log.save()
