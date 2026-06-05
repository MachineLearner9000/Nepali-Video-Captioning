import logging
import json
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

MIN_CLIP_DURATION = 3.0
MAX_CLIP_DURATION = 10.0


def get_video_duration(video_path: Path) -> float:
    """Use ffprobe to get total duration."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                str(video_path)
            ],
            capture_output=True, text=True, timeout=30
        )
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    except Exception as e:
        logger.error(f"Failed to get duration for {video_path}: {e}")
        raise


def detect_scenes(video_path: Path) -> list:
    """
    Run PySceneDetect on the video.
    Returns list of dicts: {start_time, end_time, duration, scene_index}
    """
    try:
        from scenedetect import open_video, SceneManager, ContentDetector
        video = open_video(str(video_path))
        manager = SceneManager()
        manager.add_detector(ContentDetector(threshold=27))
        manager.detect_scenes(video)
        scene_list = manager.get_scene_list()

        clips = []
        for idx, (start, end) in enumerate(scene_list):
            start_sec = start.get_seconds()
            end_sec = end.get_seconds()
            raw_duration = end_sec - start_sec

            if raw_duration < MIN_CLIP_DURATION:
                continue

            effective_end = min(end_sec, start_sec + MAX_CLIP_DURATION)
            duration = effective_end - start_sec

            clips.append({
                "scene_index": idx,
                "start_time": round(start_sec, 3),
                "end_time": round(effective_end, 3),
                "duration": round(duration, 3),
            })

        return clips
    except Exception as e:
        logger.error(f"Scene detection failed for {video_path}: {e}")
        raise
