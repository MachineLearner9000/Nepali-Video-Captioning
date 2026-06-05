# Nepali Video Annotation Tool — Complete Developer Documentation

> Stack: Django 5.x · SQLite · uv · PySceneDetect · yt-dlp · APScheduler · Jinja2/Django Templates · Vanilla JS

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Tech Stack & Tooling](#2-tech-stack--tooling)
3. [Project Structure](#3-project-structure)
4. [Database Schema](#4-database-schema)
5. [Django Apps Breakdown](#5-django-apps-breakdown)
6. [All Pages & Views](#6-all-pages--views)
7. [URL Routing](#7-url-routing)
8. [Business Logic — Scene Detection Pipeline](#8-business-logic--scene-detection-pipeline)
9. [Task Queue & Assignment Logic](#9-task-queue--assignment-logic)
10. [YouTube Embed & Clip Playback](#10-youtube-embed--clip-playback)
11. [Annotation Flow](#11-annotation-flow)
12. [Admin Panel](#12-admin-panel)
13. [API Endpoints](#13-api-endpoints)
14. [Scheduled Jobs (APScheduler)](#14-scheduled-jobs-apscheduler)
15. [Environment & Configuration](#15-environment--configuration)
16. [Setup & Installation](#16-setup--installation)
17. [Edge Cases & Guards](#17-edge-cases--guards)

---

## 1. Project Overview

A web application for annotating short video clips (derived from YouTube videos) with Nepali language labels. Annotators see one video clip at a time, embedded using YouTube's iframe API with precise start/end timestamps. Each clip is labeled across three dimensions:

| Slot | Label Type | Example Values |
|------|-----------|----------------|
| 1 | Background & Object | "outdoor_market", "road", "kitchen_utensil" |
| 2 | Subject | "woman", "child", "vehicle", "animal" |
| 3 | Action | "walking", "cooking", "talking", "selling" |

Videos are sourced by admins entering YouTube URLs. A background job downloads each video, runs PySceneDetect to find scene boundaries, slices into 3–10 second clips, records timestamps, then deletes all downloaded files.

---

## 2. Tech Stack & Tooling

| Layer | Tool | Purpose |
|-------|------|---------|
| Package manager | `uv` | Fast Python dependency management |
| Web framework | `Django 5.x` | ORM, auth, views, admin |
| Database | `SQLite` (via Django ORM) | Single-file DB, good for annotation workloads |
| Video download | `yt-dlp` | Download YouTube videos reliably |
| Scene detection | `PySceneDetect` | Find scene cut boundaries |
| Video trimming | `ffmpeg` (via `ffmpeg-python`) | Trim/probe clip durations |
| Scheduling | `APScheduler` (Django-APScheduler) | Cron-style background job runner |
| Frontend | Django Templates + Vanilla JS | No build step needed |
| YouTube playback | YouTube IFrame API | Client-side clip playback with start/end |
| Auth | Django built-in `auth` | Session-based login |
| Static files | `whitenoise` | Serve static in production |

### pyproject.toml dependencies

```toml
[project]
name = "nepali-video-annotator"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "django>=5.0",
    "scenedetect[opencv]>=0.6.3",
    "yt-dlp>=2024.1.1",
    "ffmpeg-python>=0.2.0",
    "django-apscheduler>=0.6.2",
    "whitenoise>=6.6.0",
    "pillow>=10.0.0",          # for any thumbnail work
]

[tool.uv]
dev-dependencies = [
    "django-debug-toolbar",
    "pytest-django",
    "factory-boy",
]
```

---

## 3. Project Structure

```
nepali_annotator/
├── pyproject.toml
├── uv.lock
├── manage.py
├── .env
├── db.sqlite3
├── media/                        # temp download dir (gitignored)
│   └── processing/               # videos/clips land here, get deleted after
├── static/
│   ├── css/
│   │   └── main.css
│   └── js/
│       ├── annotate.js           # YouTube IFrame + annotation submission
│       └── admin_review.js
├── templates/
│   ├── base.html
│   ├── accounts/
│   │   ├── login.html
│   │   └── logout.html
│   ├── annotator/
│   │   ├── annotate.html         # main annotation page
│   │   └── done.html             # no more clips available
│   └── admin_panel/
│       ├── dashboard.html
│       ├── video_list.html
│       ├── add_video.html
│       ├── clip_list.html
│       ├── flagged.html
│       └── review_clip.html
└── apps/
    ├── config/                   # Django project settings
    │   ├── __init__.py
    │   ├── settings.py
    │   ├── urls.py
    │   └── wsgi.py
    ├── accounts/                 # User auth
    │   ├── models.py
    │   ├── views.py
    │   ├── urls.py
    │   └── admin.py
    ├── videos/                   # Video ingestion + clip management
    │   ├── models.py
    │   ├── views.py
    │   ├── urls.py
    │   ├── admin.py
    │   ├── services/
    │   │   ├── __init__.py
    │   │   ├── downloader.py     # yt-dlp wrapper
    │   │   ├── scene_detector.py # PySceneDetect wrapper
    │   │   └── pipeline.py       # orchestrates the full job
    │   └── jobs.py               # APScheduler job definitions
    ├── annotations/              # Annotation task queue + submissions
    │   ├── models.py
    │   ├── views.py
    │   ├── urls.py
    │   ├── admin.py
    │   └── services/
    │       ├── __init__.py
    │       └── assignment.py     # task queue logic
    └── admin_panel/              # Custom admin pages (not Django admin)
        ├── views.py
        ├── urls.py
        └── decorators.py
```

---

## 4. Database Schema

All models use SQLite via Django ORM. UUIDs are used as primary keys for security (no enumerable integer IDs exposed to users).

---

### 4.1 `accounts_userprofile`

Extends Django's built-in `User`. Django `auth_user` table stays untouched.

```python
# apps/accounts/models.py

import uuid
from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_ANNOTATOR = "annotator"
    ROLE_ADMIN     = "admin"
    ROLE_CHOICES   = [(ROLE_ANNOTATOR, "Annotator"), (ROLE_ADMIN, "Admin")]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role       = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ANNOTATOR)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    def __str__(self):
        return f"{self.user.username} ({self.role})"
```

**SQL equivalent:**
```sql
CREATE TABLE accounts_userprofile (
    id          TEXT PRIMARY KEY,          -- UUID
    user_id     INTEGER NOT NULL UNIQUE,   -- FK → auth_user.id
    role        TEXT NOT NULL DEFAULT 'annotator',
    created_at  DATETIME NOT NULL
);
```

---

### 4.2 `videos_sourcevideo`

One row per YouTube video added by an admin.

```python
# apps/videos/models.py

import uuid
from django.db import models
from django.contrib.auth.models import User

class SourceVideo(models.Model):
    STATUS_PENDING    = "pending"     # waiting to be processed
    STATUS_PROCESSING = "processing"  # currently being downloaded/detected
    STATUS_DONE       = "done"        # scenes extracted, files deleted
    STATUS_FAILED     = "failed"      # pipeline error
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_DONE, "Done"),
        (STATUS_FAILED, "Failed"),
    ]

    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    youtube_url     = models.URLField(max_length=512, unique=True)
    youtube_video_id = models.CharField(max_length=20, db_index=True)  # extracted from URL
    title           = models.CharField(max_length=512, blank=True)
    added_by        = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    error_message   = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)
    processed_at    = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.title or self.youtube_url} [{self.status}]"
```

**SQL:**
```sql
CREATE TABLE videos_sourcevideo (
    id                TEXT PRIMARY KEY,
    youtube_url       TEXT NOT NULL UNIQUE,
    youtube_video_id  TEXT NOT NULL,
    title             TEXT NOT NULL DEFAULT '',
    added_by_id       INTEGER REFERENCES auth_user(id) ON DELETE SET NULL,
    status            TEXT NOT NULL DEFAULT 'pending',
    error_message     TEXT NOT NULL DEFAULT '',
    created_at        DATETIME NOT NULL,
    processed_at      DATETIME
);
CREATE INDEX idx_sourcevideo_status ON videos_sourcevideo(status);
CREATE INDEX idx_sourcevideo_yt_id  ON videos_sourcevideo(youtube_video_id);
```

---

### 4.3 `videos_videoclip`

One row per detected scene clip.

```python
class VideoClip(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_video    = models.ForeignKey(SourceVideo, on_delete=models.CASCADE, related_name="clips")

    # Timestamps (seconds, floating point for sub-second precision)
    start_time      = models.FloatField()   # original scene start in source video
    end_time        = models.FloatField()   # capped at start_time + 10 if scene > 10s
    duration        = models.FloatField()   # end_time - start_time, always 3–10

    scene_index     = models.PositiveIntegerField()  # 0-based scene number in source

    # Annotation tracking
    annotation_count = models.PositiveIntegerField(default=0)  # how many completed annotations
    is_active        = models.BooleanField(default=True)       # False = pruned or disabled

    created_at      = models.DateTimeField(auto_now_add=True)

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
        end   = int(self.end_time)
        # YouTube embed with start, end, and autoplay
        return (
            f"https://www.youtube.com/embed/{vid}"
            f"?start={start}&end={end}&autoplay=1&rel=0&modestbranding=1"
        )

    @property
    def youtube_share_url(self):
        vid   = self.source_video.youtube_video_id
        start = int(self.start_time)
        return f"https://youtu.be/{vid}?t={start}"

    def __str__(self):
        return f"Clip {self.scene_index} [{self.start_time:.2f}s–{self.end_time:.2f}s] of {self.source_video}"
```

**SQL:**
```sql
CREATE TABLE videos_videoclip (
    id                TEXT PRIMARY KEY,
    source_video_id   TEXT NOT NULL REFERENCES videos_sourcevideo(id) ON DELETE CASCADE,
    start_time        REAL NOT NULL,
    end_time          REAL NOT NULL,
    duration          REAL NOT NULL CHECK (duration >= 3.0 AND duration <= 10.0),
    scene_index       INTEGER NOT NULL,
    annotation_count  INTEGER NOT NULL DEFAULT 0,
    is_active         INTEGER NOT NULL DEFAULT 1,  -- boolean
    created_at        DATETIME NOT NULL
);
CREATE INDEX idx_clip_source    ON videos_videoclip(source_video_id);
CREATE INDEX idx_clip_active    ON videos_videoclip(is_active);
CREATE INDEX idx_clip_ann_count ON videos_videoclip(annotation_count);
```

---

### 4.4 `annotations_annotationtask`

Represents one assignment of a clip to a user. Handles the 20-minute hold.

```python
# apps/annotations/models.py

import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from apps.videos.models import VideoClip

HOLD_MINUTES = 20

class AnnotationTask(models.Model):
    STATUS_ASSIGNED   = "assigned"    # given to user, waiting
    STATUS_SUBMITTED  = "submitted"   # annotation saved
    STATUS_EXPIRED    = "expired"     # 20-min hold exceeded, reassigned
    STATUS_SKIPPED    = "skipped"     # user flagged as skip
    STATUS_FLAGGED    = "flagged"     # user flagged as duplicate/bad
    STATUS_CHOICES = [
        (STATUS_ASSIGNED,  "Assigned"),
        (STATUS_SUBMITTED, "Submitted"),
        (STATUS_EXPIRED,   "Expired"),
        (STATUS_SKIPPED,   "Skipped"),
        (STATUS_FLAGGED,   "Flagged"),
    ]

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clip        = models.ForeignKey(VideoClip, on_delete=models.CASCADE, related_name="tasks")
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    status      = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ASSIGNED)
    assigned_at = models.DateTimeField(auto_now_add=True)
    expires_at  = models.DateTimeField()        # assigned_at + 20 min
    completed_at = models.DateTimeField(null=True, blank=True)

    flag_reason  = models.CharField(max_length=50, blank=True)  # "duplicate" | "bad_quality" | "skip"
    flag_note    = models.TextField(blank=True)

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
```

**SQL:**
```sql
CREATE TABLE annotations_annotationtask (
    id           TEXT PRIMARY KEY,
    clip_id      TEXT NOT NULL REFERENCES videos_videoclip(id) ON DELETE CASCADE,
    user_id      INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    status       TEXT NOT NULL DEFAULT 'assigned',
    assigned_at  DATETIME NOT NULL,
    expires_at   DATETIME NOT NULL,
    completed_at DATETIME,
    flag_reason  TEXT NOT NULL DEFAULT '',
    flag_note    TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_task_status     ON annotations_annotationtask(status);
CREATE INDEX idx_task_expires    ON annotations_annotationtask(expires_at);
CREATE INDEX idx_task_user_stat  ON annotations_annotationtask(user_id, status);
```

---

### 4.5 `annotations_annotation`

The actual submitted label data for a clip.

```python
class Annotation(models.Model):
    id      = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task    = models.OneToOneField(AnnotationTask, on_delete=models.CASCADE, related_name="annotation")
    clip    = models.ForeignKey(VideoClip, on_delete=models.CASCADE, related_name="annotations")
    user    = models.ForeignKey(User, on_delete=models.CASCADE, related_name="annotations")

    # The 3 annotation slots
    background_object = models.CharField(max_length=100)  # slot 1
    subject           = models.CharField(max_length=100)  # slot 2
    action            = models.CharField(max_length=100)  # slot 3

    # Optional free text note
    note        = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["clip"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"Ann[{self.background_object}|{self.subject}|{self.action}] by {self.user.username}"
```

**SQL:**
```sql
CREATE TABLE annotations_annotation (
    id                TEXT PRIMARY KEY,
    task_id           TEXT NOT NULL UNIQUE REFERENCES annotations_annotationtask(id),
    clip_id           TEXT NOT NULL REFERENCES videos_videoclip(id) ON DELETE CASCADE,
    user_id           INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    background_object TEXT NOT NULL,
    subject           TEXT NOT NULL,
    action            TEXT NOT NULL,
    note              TEXT NOT NULL DEFAULT '',
    submitted_at      DATETIME NOT NULL
);
CREATE INDEX idx_ann_clip ON annotations_annotation(clip_id);
CREATE INDEX idx_ann_user ON annotations_annotation(user_id);
```

---

### 4.6 `annotations_labeloption`

Admin-managed vocabulary for autocomplete/dropdown values.

```python
class LabelOption(models.Model):
    SLOT_BG_OBJ  = "background_object"
    SLOT_SUBJECT = "subject"
    SLOT_ACTION  = "action"
    SLOT_CHOICES = [
        (SLOT_BG_OBJ,  "Background & Object"),
        (SLOT_SUBJECT, "Subject"),
        (SLOT_ACTION,  "Action"),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slot       = models.CharField(max_length=30, choices=SLOT_CHOICES)
    value      = models.CharField(max_length=100)   # the label text
    value_np   = models.CharField(max_length=200, blank=True)  # Nepali translation
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("slot", "value")]
        ordering = ["slot", "value"]
```

**SQL:**
```sql
CREATE TABLE annotations_labeloption (
    id         TEXT PRIMARY KEY,
    slot       TEXT NOT NULL,
    value      TEXT NOT NULL,
    value_np   TEXT NOT NULL DEFAULT '',
    is_active  INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    UNIQUE(slot, value)
);
```

---

### 4.7 `videos_processingjoblog`

Audit trail for every pipeline run.

```python
class ProcessingJobLog(models.Model):
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_video = models.ForeignKey(SourceVideo, on_delete=models.CASCADE, related_name="logs")
    started_at   = models.DateTimeField(auto_now_add=True)
    finished_at  = models.DateTimeField(null=True, blank=True)
    clips_found  = models.PositiveIntegerField(default=0)
    clips_pruned = models.PositiveIntegerField(default=0)  # < 3s clips dropped
    clips_saved  = models.PositiveIntegerField(default=0)
    success      = models.BooleanField(default=False)
    log_output   = models.TextField(blank=True)
```

---

## 5. Django Apps Breakdown

### `apps/accounts`
- Custom login/logout views (using `django.contrib.auth`)
- `UserProfile` model + signal to auto-create on `User` creation
- Middleware or mixin to require login everywhere except `/login`

### `apps/videos`
- `SourceVideo` + `VideoClip` models
- Pipeline services: `downloader.py`, `scene_detector.py`, `pipeline.py`
- APScheduler job in `jobs.py`
- Admin-facing views for adding videos and viewing clip lists

### `apps/annotations`
- `AnnotationTask`, `Annotation`, `LabelOption` models
- Assignment service in `services/assignment.py`
- Annotator views: `/annotate` (main page), submit, flag, skip

### `apps/admin_panel`
- Custom (non-Django-admin) views for admin users
- Dashboard, flagged review, user stats, video management

---

## 6. All Pages & Views

### Public / Auth

| URL | View | Template | Description |
|-----|------|----------|-------------|
| `/login/` | `accounts.views.login_view` | `accounts/login.html` | Login form |
| `/logout/` | `accounts.views.logout_view` | redirect | POST-only logout |

---

### Annotator Pages (login required, role=any)

| URL | View | Template | Description |
|-----|------|----------|-------------|
| `/annotate/` | `annotations.views.annotate_view` | `annotator/annotate.html` | Main annotation page |
| `/annotate/submit/` | `annotations.views.submit_annotation` | — (JSON) | POST: submit 3 labels |
| `/annotate/skip/` | `annotations.views.skip_clip` | — (JSON) | POST: skip this clip |
| `/annotate/flag/` | `annotations.views.flag_clip` | — (JSON) | POST: flag duplicate/bad |
| `/annotate/done/` | `annotations.views.done_view` | `annotator/done.html` | No clips available |

---

### Admin Panel Pages (login required, role=admin)

| URL | View | Template | Description |
|-----|------|----------|-------------|
| `/admin-panel/` | `admin_panel.views.dashboard` | `admin_panel/dashboard.html` | Stats overview |
| `/admin-panel/videos/` | `admin_panel.views.video_list` | `admin_panel/video_list.html` | List all source videos |
| `/admin-panel/videos/add/` | `admin_panel.views.add_video` | `admin_panel/add_video.html` | Add YouTube URL |
| `/admin-panel/videos/<id>/clips/` | `admin_panel.views.clip_list` | `admin_panel/clip_list.html` | Clips for a video |
| `/admin-panel/flagged/` | `admin_panel.views.flagged_list` | `admin_panel/flagged.html` | All flagged tasks |
| `/admin-panel/flagged/<task_id>/` | `admin_panel.views.review_task` | `admin_panel/review_clip.html` | Review a single flag |
| `/admin-panel/flagged/<task_id>/approve/` | `admin_panel.views.approve_flag` | — (redirect) | Mark clip inactive |
| `/admin-panel/flagged/<task_id>/dismiss/` | `admin_panel.views.dismiss_flag` | — (redirect) | Dismiss, keep clip |
| `/admin-panel/labels/` | `admin_panel.views.label_list` | `admin_panel/labels.html` | Manage label vocabulary |
| `/admin-panel/labels/add/` | `admin_panel.views.add_label` | — (modal/JSON) | Add label option |

---

## 7. URL Routing

```python
# apps/config/urls.py
from django.urls import path, include

urlpatterns = [
    path("login/",   include("apps.accounts.urls")),
    path("annotate/",include("apps.annotations.urls")),
    path("admin-panel/", include("apps.admin_panel.urls")),
    # Django's built-in admin disabled or restricted to superusers
    # path("django-admin/", admin.site.urls),
]
```

```python
# apps/annotations/urls.py
from django.urls import path
from . import views

app_name = "annotations"
urlpatterns = [
    path("",        views.annotate_view,       name="annotate"),
    path("submit/", views.submit_annotation,   name="submit"),
    path("skip/",   views.skip_clip,           name="skip"),
    path("flag/",   views.flag_clip,           name="flag"),
    path("done/",   views.done_view,           name="done"),
]
```

---

## 8. Business Logic — Scene Detection Pipeline

### 8.1 Downloader (`apps/videos/services/downloader.py`)

```python
import yt_dlp
import os
from pathlib import Path

PROCESSING_DIR = Path("media/processing")

def download_video(youtube_url: str, video_id: str) -> Path:
    """Download a YouTube video to media/processing/<video_id>.mp4"""
    PROCESSING_DIR.mkdir(parents=True, exist_ok=True)
    output_path = PROCESSING_DIR / f"{video_id}.mp4"

    ydl_opts = {
        "format": "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/mp4",
        "outtmpl": str(output_path.with_suffix("")),  # yt-dlp adds ext
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "retries": 3,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        title = info.get("title", "")

    # yt-dlp may produce <id>.mp4
    final = PROCESSING_DIR / f"{video_id}.mp4"
    return final, title


def delete_video(path: Path):
    if path.exists():
        path.unlink()
```

---

### 8.2 Scene Detector (`apps/videos/services/scene_detector.py`)

```python
import subprocess
import json
from pathlib import Path
from scenedetect import open_video, SceneManager, ContentDetector

MIN_CLIP_DURATION = 3.0   # seconds
MAX_CLIP_DURATION = 10.0  # seconds

def get_video_duration(video_path: Path) -> float:
    """Use ffprobe to get total duration."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            str(video_path)
        ],
        capture_output=True, text=True
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def detect_scenes(video_path: Path) -> list[dict]:
    """
    Run PySceneDetect on the video.
    Returns list of dicts: {start_time, end_time, duration, scene_index}
    Clips < MIN are pruned. Clips > MAX are capped at start + MAX.
    """
    video = open_video(str(video_path))
    manager = SceneManager()
    # threshold=27 is PySceneDetect default; tune for Nepali video content
    manager.add_detector(ContentDetector(threshold=27))
    manager.detect_scenes(video)

    scene_list = manager.get_scene_list()

    clips = []
    for idx, (start, end) in enumerate(scene_list):
        start_sec = start.get_seconds()
        end_sec   = end.get_seconds()
        raw_duration = end_sec - start_sec

        if raw_duration < MIN_CLIP_DURATION:
            # prune — don't save to DB
            continue

        # cap at 10 seconds
        effective_end = min(end_sec, start_sec + MAX_CLIP_DURATION)
        duration      = effective_end - start_sec

        clips.append({
            "scene_index": idx,
            "start_time":  round(start_sec, 3),
            "end_time":    round(effective_end, 3),
            "duration":    round(duration, 3),
            "pruned":      False,
        })

    return clips
```

**Key rule summary:**
- Duration < 3s → skip, never saved to DB
- Duration 3–10s → save as-is
- Duration > 10s → save but `end_time = start_time + 10`, `duration = 10`

---

### 8.3 Pipeline Orchestrator (`apps/videos/services/pipeline.py`)

```python
import logging
from django.utils import timezone
from django.db import transaction

from apps.videos.models import SourceVideo, VideoClip, ProcessingJobLog
from .downloader import download_video, delete_video
from .scene_detector import detect_scenes

logger = logging.getLogger(__name__)


def extract_youtube_id(url: str) -> str:
    """Extract video ID from various YouTube URL formats."""
    import re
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
    # Atomically claim one video to prevent race conditions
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

        # Step 1: download
        youtube_id = extract_youtube_id(video.youtube_url)
        video_path, title = download_video(video.youtube_url, youtube_id)

        if title and not video.title:
            video.title = title[:512]

        # Step 2: detect scenes
        clips_data = detect_scenes(video_path)

        pruned_count = 0
        saved_count  = 0

        # Step 3: save clips to DB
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

        # Step 4: update status
        video.status       = SourceVideo.STATUS_DONE
        video.processed_at = timezone.now()
        video.save(update_fields=["status", "processed_at", "title"])

        log.clips_found  = len(clips_data) + pruned_count
        log.clips_pruned = pruned_count
        log.clips_saved  = saved_count
        log.success      = True

        logger.info(f"Done: {saved_count} clips saved, {pruned_count} pruned.")

    except Exception as e:
        logger.exception(f"Pipeline failed for {video.youtube_url}")
        video.status        = SourceVideo.STATUS_FAILED
        video.error_message = str(e)
        video.save(update_fields=["status", "error_message"])
        log.log_output = str(e)

    finally:
        # Step 5: always delete downloaded file
        if video_path:
            delete_video(video_path)

        log.finished_at = timezone.now()
        log.save()
```

---

## 9. Task Queue & Assignment Logic

### 9.1 Assignment Service (`apps/annotations/services/assignment.py`)

```python
from django.utils import timezone
from django.db import transaction
from apps.videos.models import VideoClip
from apps.annotations.models import AnnotationTask

HOLD_MINUTES = 20
MAX_ANNOTATIONS_PER_CLIP = 3  # how many unique annotations we want per clip


def expire_stale_tasks():
    """
    Mark any ASSIGNED tasks past their expires_at as EXPIRED.
    Run this before every assignment attempt (or as a cron job).
    """
    now = timezone.now()
    stale = AnnotationTask.objects.filter(
        status=AnnotationTask.STATUS_ASSIGNED,
        expires_at__lt=now,
    )
    count = stale.update(status=AnnotationTask.STATUS_EXPIRED)
    return count


def get_or_create_task_for_user(user) -> AnnotationTask | None:
    """
    1. First expire stale tasks.
    2. Check if user already has an ASSIGNED task → return it (resume).
    3. If not, find a clip that:
       - is_active=True
       - has fewer than MAX_ANNOTATIONS_PER_CLIP completed annotations
       - has no ASSIGNED (non-expired) task held by this user
       - has no ASSIGNED (non-expired) task held by anyone else if possible
         (prefer clips with zero current holders)
    4. Create and return a new AnnotationTask.
    5. Return None if no clips available.
    """
    expire_stale_tasks()

    # Resume existing task if any
    existing = AnnotationTask.objects.filter(
        user=user,
        status=AnnotationTask.STATUS_ASSIGNED,
    ).select_related("clip__source_video").first()
    if existing:
        return existing

    with transaction.atomic():
        # Find clips already seen/submitted by this user (exclude them)
        already_seen_clip_ids = AnnotationTask.objects.filter(
            user=user,
            status__in=[
                AnnotationTask.STATUS_SUBMITTED,
                AnnotationTask.STATUS_FLAGGED,
                AnnotationTask.STATUS_SKIPPED,
                AnnotationTask.STATUS_ASSIGNED,
            ]
        ).values_list("clip_id", flat=True)

        # Clips currently held by anyone (ASSIGNED and not expired)
        currently_held_clip_ids = AnnotationTask.objects.filter(
            status=AnnotationTask.STATUS_ASSIGNED,
            expires_at__gte=timezone.now(),
        ).values_list("clip_id", flat=True)

        # Prefer clips not held by anyone else; fallback to held ones
        candidate = (
            VideoClip.objects
            .select_for_update(skip_locked=True)
            .filter(is_active=True)
            .filter(annotation_count__lt=MAX_ANNOTATIONS_PER_CLIP)
            .exclude(id__in=already_seen_clip_ids)
            .exclude(id__in=currently_held_clip_ids)
            .order_by("annotation_count", "created_at")
            .first()
        )

        # Fallback: allow held clips (different user, could submit simultaneously)
        if not candidate:
            candidate = (
                VideoClip.objects
                .select_for_update(skip_locked=True)
                .filter(is_active=True)
                .filter(annotation_count__lt=MAX_ANNOTATIONS_PER_CLIP)
                .exclude(id__in=already_seen_clip_ids)
                .order_by("annotation_count", "created_at")
                .first()
            )

        if not candidate:
            return None

        task = AnnotationTask.objects.create(
            clip=candidate,
            user=user,
            status=AnnotationTask.STATUS_ASSIGNED,
        )
        return task


def submit_annotation(task, background_object, subject, action, note=""):
    """Save annotation, update task status and clip counter."""
    from apps.annotations.models import Annotation
    from django.db.models import F

    if task.status != AnnotationTask.STATUS_ASSIGNED:
        raise ValueError("Task is not in ASSIGNED status.")

    with transaction.atomic():
        ann = Annotation.objects.create(
            task=task,
            clip=task.clip,
            user=task.user,
            background_object=background_object,
            subject=subject,
            action=action,
            note=note,
        )
        task.status       = AnnotationTask.STATUS_SUBMITTED
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at"])

        # Increment clip counter atomically
        VideoClip.objects.filter(id=task.clip_id).update(
            annotation_count=F("annotation_count") + 1
        )

    return ann


def flag_task(task, reason: str, note: str = ""):
    """reason: 'duplicate' | 'bad_quality' | 'skip'"""
    allowed = {"duplicate", "bad_quality", "skip"}
    if reason not in allowed:
        raise ValueError(f"Invalid flag reason: {reason}")

    status_map = {
        "skip": AnnotationTask.STATUS_SKIPPED,
        "duplicate": AnnotationTask.STATUS_FLAGGED,
        "bad_quality": AnnotationTask.STATUS_FLAGGED,
    }

    task.status       = status_map[reason]
    task.flag_reason  = reason
    task.flag_note    = note
    task.completed_at = timezone.now()
    task.save(update_fields=["status", "flag_reason", "flag_note", "completed_at"])
```

---

## 10. YouTube Embed & Clip Playback

### 10.1 How YouTube Time Parameters Work

YouTube iframe embed supports:
```
https://www.youtube.com/embed/{VIDEO_ID}?start={START_SEC}&end={END_SEC}
```

- `start` and `end` must be **integers** (whole seconds).
- The player will play only the specified range.
- `autoplay=1` starts immediately.
- `rel=0` hides related videos at end.

### 10.2 Frontend Annotate Template (`templates/annotator/annotate.html`)

```html
{% extends "base.html" %}
{% block content %}

<div id="annotation-wrapper">
  <!-- YouTube Player Container -->
  <div id="player-container">
    <div id="yt-player"></div>
    <div id="clip-info">
      <span>Clip {{ task.clip.scene_index }}</span> —
      <span>{{ task.clip.start_time|floatformat:1 }}s → {{ task.clip.end_time|floatformat:1 }}s</span>
      <span>({{ task.clip.duration|floatformat:1 }}s)</span>
    </div>
    <button id="replay-btn" type="button">↺ Replay</button>
  </div>

  <!-- Annotation Slots -->
  <form id="annotation-form">
    {% csrf_token %}
    <input type="hidden" name="task_id" value="{{ task.id }}">

    <div class="slot">
      <label>Slot 1: Background & Object</label>
      <input type="text" name="background_object" id="bg_obj"
             list="bg-obj-options" required autocomplete="off">
      <datalist id="bg-obj-options">
        {% for opt in label_options.background_object %}
          <option value="{{ opt.value }}">{{ opt.value_np }}</option>
        {% endfor %}
      </datalist>
    </div>

    <div class="slot">
      <label>Slot 2: Subject</label>
      <input type="text" name="subject" id="subject"
             list="subject-options" required autocomplete="off">
      <datalist id="subject-options">
        {% for opt in label_options.subject %}
          <option value="{{ opt.value }}">{{ opt.value_np }}</option>
        {% endfor %}
      </datalist>
    </div>

    <div class="slot">
      <label>Slot 3: Action</label>
      <input type="text" name="action" id="action"
             list="action-options" required autocomplete="off">
      <datalist id="action-options">
        {% for opt in label_options.action %}
          <option value="{{ opt.value }}">{{ opt.value_np }}</option>
        {% endfor %}
      </datalist>
    </div>

    <div class="form-actions">
      <button type="submit" id="submit-btn">Submit</button>
      <button type="button" id="skip-btn">Skip</button>
      <button type="button" id="flag-duplicate-btn">Flag: Duplicate</button>
      <button type="button" id="flag-bad-btn">Flag: Bad Quality</button>
    </div>
  </form>

  <!-- Timer display -->
  <div id="task-timer">
    Time remaining: <span id="timer-display">20:00</span>
  </div>
</div>

<script>
  // Injected from Django context
  const YT_VIDEO_ID = "{{ task.clip.source_video.youtube_video_id }}";
  const CLIP_START  = {{ task.clip.start_time|floatformat:0 }};  // integer seconds
  const CLIP_END    = {{ task.clip.end_time|floatformat:0 }};
  const TASK_ID     = "{{ task.id }}";
  const EXPIRES_AT  = "{{ task.expires_at.isoformat }}";  // ISO string for JS countdown
  const SUBMIT_URL  = "{% url 'annotations:submit' %}";
  const SKIP_URL    = "{% url 'annotations:skip' %}";
  const FLAG_URL    = "{% url 'annotations:flag' %}";
  const CSRF_TOKEN  = "{{ csrf_token }}";
</script>
<script src="https://www.youtube.com/iframe_api"></script>
<script src="{% static 'js/annotate.js' %}"></script>
{% endblock %}
```

### 10.3 `static/js/annotate.js`

```javascript
let player;
let replayInterval;

// YouTube IFrame API callback — called automatically when API loads
function onYouTubeIframeAPIReady() {
  player = new YT.Player("yt-player", {
    height: "360",
    width: "640",
    videoId: YT_VIDEO_ID,
    playerVars: {
      start:           CLIP_START,
      end:             CLIP_END,
      autoplay:        1,
      rel:             0,
      modestbranding:  1,
      controls:        1,
      // 'playlist' trick: repeat the same video so end boundary loops
      loop:            0,
    },
    events: {
      onReady:       onPlayerReady,
      onStateChange: onPlayerStateChange,
    },
  });
}

function onPlayerReady(event) {
  event.target.playVideo();
  // Safety: seek to start in case API loaded with cached position
  event.target.seekTo(CLIP_START, true);
  startExpiryCountdown();
}

function onPlayerStateChange(event) {
  // YT.PlayerState.ENDED = 0
  // When video ends (hits `end` param), player fires ENDED state
  // Auto-replay the clip
  if (event.data === YT.PlayerState.ENDED) {
    setTimeout(() => {
      player.seekTo(CLIP_START, true);
      player.playVideo();
    }, 800);
  }
}

document.getElementById("replay-btn").addEventListener("click", () => {
  player.seekTo(CLIP_START, true);
  player.playVideo();
});

// ── Annotation form submission ──────────────────────────────────────
document.getElementById("annotation-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const res = await postJSON(SUBMIT_URL, {
    task_id:           TASK_ID,
    background_object: fd.get("background_object"),
    subject:           fd.get("subject"),
    action:            fd.get("action"),
    csrfmiddlewaretoken: CSRF_TOKEN,
  });
  if (res.ok) {
    window.location.href = "/annotate/";  // load next clip (refresh = new task)
  } else {
    alert("Submission failed. Please try again.");
  }
});

document.getElementById("skip-btn").addEventListener("click", async () => {
  if (!confirm("Skip this clip?")) return;
  await postJSON(SKIP_URL, { task_id: TASK_ID, csrfmiddlewaretoken: CSRF_TOKEN });
  window.location.href = "/annotate/";
});

document.getElementById("flag-duplicate-btn").addEventListener("click", async () => {
  await postJSON(FLAG_URL, {
    task_id: TASK_ID, reason: "duplicate",
    csrfmiddlewaretoken: CSRF_TOKEN
  });
  window.location.href = "/annotate/";
});

document.getElementById("flag-bad-btn").addEventListener("click", async () => {
  await postJSON(FLAG_URL, {
    task_id: TASK_ID, reason: "bad_quality",
    csrfmiddlewaretoken: CSRF_TOKEN
  });
  window.location.href = "/annotate/";
});

// ── Expiry countdown timer ──────────────────────────────────────────
function startExpiryCountdown() {
  const expiresAt = new Date(EXPIRES_AT);
  const display   = document.getElementById("timer-display");

  function tick() {
    const remaining = Math.max(0, expiresAt - Date.now());
    const mins = Math.floor(remaining / 60000);
    const secs = Math.floor((remaining % 60000) / 1000);
    display.textContent = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;

    if (remaining <= 0) {
      display.textContent = "EXPIRED";
      // Optionally auto-redirect
      setTimeout(() => window.location.href = "/annotate/", 2000);
    }
  }

  tick();
  setInterval(tick, 1000);
}

// ── Utility ──────────────────────────────────────────────────────────
async function postJSON(url, data) {
  return fetch(url, {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify(data),
  });
}
```

**Note on YouTube's `end` parameter:** The YouTube IFrame API respects `end` to stop at that second. When `onStateChange` fires with `ENDED`, we seek back to `CLIP_START` for a seamless loop. This means annotators never see content outside the clip window.

---

## 11. Annotation Flow

### 11.1 `annotate_view` (GET)

```python
# apps/annotations/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
import json

from .services.assignment import get_or_create_task_for_user, submit_annotation, flag_task
from .models import LabelOption


@login_required
def annotate_view(request):
    task = get_or_create_task_for_user(request.user)

    if task is None:
        return redirect("annotations:done")

    # Group label options by slot for template
    label_options = {
        "background_object": list(
            LabelOption.objects.filter(slot="background_object", is_active=True).values("value", "value_np")
        ),
        "subject": list(
            LabelOption.objects.filter(slot="subject", is_active=True).values("value", "value_np")
        ),
        "action": list(
            LabelOption.objects.filter(slot="action", is_active=True).values("value", "value_np")
        ),
    }

    return render(request, "annotator/annotate.html", {
        "task":          task,
        "label_options": label_options,
    })


@login_required
def submit_annotation_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data    = json.loads(request.body)
    task_id = data.get("task_id")

    try:
        from .models import AnnotationTask
        task = AnnotationTask.objects.get(id=task_id, user=request.user,
                                          status=AnnotationTask.STATUS_ASSIGNED)
    except AnnotationTask.DoesNotExist:
        return JsonResponse({"error": "Task not found or already completed"}, status=404)

    bg_obj  = data.get("background_object", "").strip()
    subject = data.get("subject", "").strip()
    action  = data.get("action", "").strip()

    if not all([bg_obj, subject, action]):
        return JsonResponse({"error": "All 3 annotation slots are required"}, status=400)

    submit_annotation(task, bg_obj, subject, action)
    return JsonResponse({"ok": True})


@login_required
def skip_clip(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    data = json.loads(request.body)
    from .models import AnnotationTask
    try:
        task = AnnotationTask.objects.get(id=data["task_id"], user=request.user,
                                          status=AnnotationTask.STATUS_ASSIGNED)
        flag_task(task, "skip")
    except AnnotationTask.DoesNotExist:
        pass
    return JsonResponse({"ok": True})


@login_required
def flag_clip(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    data   = json.loads(request.body)
    reason = data.get("reason", "")
    from .models import AnnotationTask
    try:
        task = AnnotationTask.objects.get(id=data["task_id"], user=request.user,
                                          status=AnnotationTask.STATUS_ASSIGNED)
        flag_task(task, reason, note=data.get("note", ""))
    except AnnotationTask.DoesNotExist:
        pass
    return JsonResponse({"ok": True})


@login_required
def done_view(request):
    return render(request, "annotator/done.html")
```

---

## 12. Admin Panel

### 12.1 Decorator

```python
# apps/admin_panel/decorators.py
from functools import wraps
from django.http import HttpResponseForbidden

def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())
        if not hasattr(request.user, "profile") or not request.user.profile.is_admin():
            return HttpResponseForbidden("Admin access required.")
        return view_func(request, *args, **kwargs)
    return wrapper
```

### 12.2 Dashboard View

```python
# apps/admin_panel/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta

from apps.videos.models import SourceVideo, VideoClip
from apps.annotations.models import AnnotationTask, Annotation
from .decorators import admin_required


@admin_required
def dashboard(request):
    context = {
        "total_videos":      SourceVideo.objects.count(),
        "pending_videos":    SourceVideo.objects.filter(status="pending").count(),
        "processing_videos": SourceVideo.objects.filter(status="processing").count(),
        "done_videos":       SourceVideo.objects.filter(status="done").count(),
        "failed_videos":     SourceVideo.objects.filter(status="failed").count(),
        "total_clips":       VideoClip.objects.filter(is_active=True).count(),
        "total_annotations": Annotation.objects.count(),
        "flagged_count":     AnnotationTask.objects.filter(status="flagged").count(),
        "skipped_count":     AnnotationTask.objects.filter(status="skipped").count(),
        "active_tasks":      AnnotationTask.objects.filter(
                                status="assigned",
                                expires_at__gte=timezone.now()
                             ).count(),
    }
    return render(request, "admin_panel/dashboard.html", context)


@admin_required
def add_video(request):
    from apps.videos.models import SourceVideo
    from apps.videos.services.pipeline import extract_youtube_id

    if request.method == "POST":
        url = request.POST.get("youtube_url", "").strip()
        if not url:
            return render(request, "admin_panel/add_video.html", {"error": "URL required"})
        try:
            yt_id = extract_youtube_id(url)
        except ValueError as e:
            return render(request, "admin_panel/add_video.html", {"error": str(e)})

        if SourceVideo.objects.filter(youtube_url=url).exists():
            return render(request, "admin_panel/add_video.html", {"error": "Video already added"})

        SourceVideo.objects.create(
            youtube_url=url,
            youtube_video_id=yt_id,
            added_by=request.user,
        )
        return redirect("admin_panel:video_list")

    return render(request, "admin_panel/add_video.html")


@admin_required
def flagged_list(request):
    tasks = (
        AnnotationTask.objects
        .filter(status__in=["flagged", "skipped"])
        .select_related("clip__source_video", "user")
        .order_by("-completed_at")
    )
    return render(request, "admin_panel/flagged.html", {"tasks": tasks})


@admin_required
def review_task(request, task_id):
    task = get_object_or_404(
        AnnotationTask.objects.select_related("clip__source_video", "user"),
        id=task_id,
        status__in=["flagged", "skipped"]
    )
    return render(request, "admin_panel/review_clip.html", {"task": task})


@admin_required
def approve_flag(request, task_id):
    """Admin agrees: deactivate the clip."""
    task = get_object_or_404(AnnotationTask, id=task_id)
    VideoClip.objects.filter(id=task.clip_id).update(is_active=False)
    task.status = "reviewed_approved"
    task.save(update_fields=["status"])
    return redirect("admin_panel:flagged_list")


@admin_required
def dismiss_flag(request, task_id):
    """Admin disagrees: clip stays active."""
    task = get_object_or_404(AnnotationTask, id=task_id)
    task.status = "reviewed_dismissed"
    task.save(update_fields=["status"])
    return redirect("admin_panel:flagged_list")
```

---

## 13. API Endpoints

All endpoints are Django views returning JSON. No DRF needed.

| Method | URL | Auth | Input | Output |
|--------|-----|------|-------|--------|
| POST | `/annotate/submit/` | login | `{task_id, background_object, subject, action}` | `{ok: true}` |
| POST | `/annotate/skip/` | login | `{task_id}` | `{ok: true}` |
| POST | `/annotate/flag/` | login | `{task_id, reason, note?}` | `{ok: true}` |
| GET  | `/annotate/` | login | — | HTML page with embedded task |
| POST | `/admin-panel/videos/add/` | admin | `{youtube_url}` | redirect |
| POST | `/admin-panel/flagged/<id>/approve/` | admin | — | redirect |
| POST | `/admin-panel/flagged/<id>/dismiss/` | admin | — | redirect |

---

## 14. Scheduled Jobs (APScheduler)

### 14.1 Setup (`apps/videos/jobs.py`)

```python
# apps/videos/jobs.py
import logging
from django_apscheduler.jobstores import DjangoJobStore
from apscheduler.schedulers.background import BackgroundScheduler

from .services.pipeline import process_next_pending_video
from apps.annotations.services.assignment import expire_stale_tasks

logger = logging.getLogger(__name__)


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # Job 1: Process one pending video every 5 minutes
    # One at a time prevents disk/CPU overload
    scheduler.add_job(
        process_next_pending_video,
        trigger="interval",
        minutes=5,
        id="process_pending_video",
        replace_existing=True,
        max_instances=1,        # CRITICAL: never run two at once
        misfire_grace_time=60,
    )

    # Job 2: Expire stale tasks every 2 minutes
    scheduler.add_job(
        expire_stale_tasks,
        trigger="interval",
        minutes=2,
        id="expire_stale_tasks",
        replace_existing=True,
        max_instances=1,
    )

    scheduler.start()
    logger.info("APScheduler started.")
    return scheduler
```

### 14.2 Start in `AppConfig.ready()`

```python
# apps/videos/apps.py
from django.apps import AppConfig

class VideosConfig(AppConfig):
    name = "apps.videos"

    def ready(self):
        import os
        # Only start in the main process (not in Django's auto-reloader child)
        if os.environ.get("RUN_MAIN") != "true":
            return
        from .jobs import start_scheduler
        start_scheduler()
```

### 14.3 Job Behavior Summary

| Job | Interval | Behavior |
|-----|----------|---------|
| `process_pending_video` | Every 5 min | Picks the oldest `pending` video, runs full pipeline, marks `done` or `failed`. `max_instances=1` ensures only one download/detection runs at a time. |
| `expire_stale_tasks` | Every 2 min | Marks `ASSIGNED` tasks past `expires_at` as `EXPIRED`, making those clips available for reassignment. |

---

## 15. Environment & Configuration

### `.env`

```env
SECRET_KEY=your-very-long-random-secret-key
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
ALLOWED_HOSTS=localhost,127.0.0.1
MEDIA_ROOT=media/
STATIC_ROOT=staticfiles/
```

### `settings.py` (key parts)

```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG      = os.environ.get("DEBUG", "False") == "True"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_apscheduler",
    "apps.accounts",
    "apps.videos",
    "apps.annotations",
    "apps.admin_panel",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # WAL mode for better concurrent reads during annotation
        "OPTIONS": {"timeout": 20},
    }
}

# Enable WAL mode for SQLite (better concurrency)
# In a data migration or startup:
# from django.db import connection
# connection.cursor().execute("PRAGMA journal_mode=WAL;")

LOGIN_URL          = "/login/"
LOGIN_REDIRECT_URL = "/annotate/"
LOGOUT_REDIRECT_URL = "/login/"

MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL  = "/media/"

STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_URL  = "/static/"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# APScheduler
APSCHEDULER_DATETIME_FORMAT = "N j, Y, f:s a"
APSCHEDULER_RUN_NOW_TIMEOUT = 25

# Session
SESSION_COOKIE_AGE      = 86400 * 7  # 7 days
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
```

---

## 16. Setup & Installation

```bash
# 1. Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Create project and venv
uv init nepali-annotator
cd nepali-annotator
uv venv

# 3. Install dependencies
uv sync

# 4. Install system dependency: ffmpeg
# Ubuntu/Debian:
sudo apt install ffmpeg
# macOS:
brew install ffmpeg

# 5. Set up environment
cp .env.example .env
# Edit .env with your SECRET_KEY

# 6. Run migrations
uv run python manage.py migrate

# 7. Create superuser (gets admin role automatically)
uv run python manage.py createsuperuser

# 8. Create admin profile manually or via shell:
uv run python manage.py shell
>>> from django.contrib.auth.models import User
>>> from apps.accounts.models import UserProfile
>>> u = User.objects.get(username='admin')
>>> UserProfile.objects.create(user=u, role='admin')

# 9. Load initial label vocabulary
uv run python manage.py loaddata initial_labels.json

# 10. Run development server
uv run python manage.py runserver
```

### `initial_labels.json` fixture (example)

```json
[
  {"model": "annotations.labeloption", "pk": "00000001-0000-0000-0000-000000000001",
   "fields": {"slot": "background_object", "value": "outdoor_market", "value_np": "बाहिरी बजार", "is_active": true}},
  {"model": "annotations.labeloption", "pk": "00000001-0000-0000-0000-000000000002",
   "fields": {"slot": "subject", "value": "woman", "value_np": "महिला", "is_active": true}},
  {"model": "annotations.labeloption", "pk": "00000001-0000-0000-0000-000000000003",
   "fields": {"slot": "action", "value": "walking", "value_np": "हिंड्दै", "is_active": true}}
]
```

---

## 17. Edge Cases & Guards

| Scenario | Handling |
|----------|---------|
| YouTube video unavailable/deleted | `yt-dlp` raises `DownloadError` → caught in pipeline, video marked `failed`, `error_message` set |
| Scene detector finds no scenes | `clips = []` → video marked `done` with 0 clips, logged |
| Clip exactly 3.0s | Included (≥ 3.0 check) |
| Clip exactly 10.0s | Included (≤ 10.0 check) |
| Clip < 3s | Pruned — never inserted into DB |
| Clip > 10s | `end_time = start_time + 10`, saved with duration=10 |
| Same YouTube URL submitted twice | `unique=True` on `youtube_url` → DB IntegrityError caught in view |
| User submits after task expires | View checks `status==ASSIGNED` before saving → returns 404 |
| Two users get same clip | `select_for_update(skip_locked=True)` + prefer un-held clips; max 3 annotations per clip enforced via `annotation_count` |
| Annotator floods submits | Task is `OneToOneField` to Annotation — duplicate submit returns error |
| Admin deactivates clip mid-annotation | Annotator can still submit (task already assigned); new assignments skip `is_active=False` clips |
| ffmpeg not installed | Pipeline raises `FileNotFoundError` → caught, video marked `failed` |
| Processing dir full / disk error | Caught generically → video marked `failed` |
| APScheduler fires twice (server restart) | `replace_existing=True` + `max_instances=1` prevents double runs |
| SQLite concurrent writes | WAL mode + `select_for_update` prevents conflicts |
| User with no profile (new signup) | Signal `post_save` on `User` auto-creates `UserProfile` with role=annotator |

### `accounts/signals.py` — auto-create profile

```python
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile

@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)
```

```python
# accounts/apps.py
class AccountsConfig(AppConfig):
    name = "apps.accounts"

    def ready(self):
        import apps.accounts.signals  # noqa
```

---

## Summary Diagram

```
Admin adds YouTube URL
        │
        ▼
SourceVideo (status=pending)
        │
  [APScheduler, every 5 min]
        │
        ▼
  Download via yt-dlp ──► media/processing/<id>.mp4
        │
        ▼
  PySceneDetect ──► scene list [(start,end), ...]
        │
        ▼
  For each scene:
    - duration < 3s  → PRUNE (skip)
    - 3s ≤ dur ≤ 10s → VideoClip (as-is)
    - duration > 10s → VideoClip (end_time = start + 10)
        │
        ▼
  VideoClip rows saved to DB
  Downloaded files deleted
  SourceVideo.status = done
        │
  [APScheduler, every 2 min]
        │
        ▼
  Expire tasks older than 20 min
        │
Annotator visits /annotate/
        │
        ▼
  get_or_create_task_for_user()
    - resume existing ASSIGNED task, OR
    - find clip with annotation_count < 3, not seen by user
    - create AnnotationTask (expires in 20 min)
        │
        ▼
  YouTube IFrame with ?start=N&end=M
        │
  Annotator fills 3 slots → Submit / Skip / Flag
        │
   ┌────┴────────────────┐
Submit          Flag/Skip
   │                │
Annotation      AnnotationTask.status = flagged/skipped
saved           Admin reviews → approve (deactivate clip)
                              or dismiss (clip stays)
```

---

*This document is the single source of truth for the Nepali Video Annotation Tool. All schema, logic, and tooling decisions are captured here. Start from Section 16 for setup.*