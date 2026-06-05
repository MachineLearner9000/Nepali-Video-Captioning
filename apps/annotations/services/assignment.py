from django.utils import timezone
from django.db import transaction
from django.db.models import F
from apps.videos.models import VideoClip
from apps.annotations.models import AnnotationTask, Annotation

HOLD_MINUTES = 20
MAX_ANNOTATIONS_PER_CLIP = 3


def expire_stale_tasks():
    """Mark any ASSIGNED tasks past their expires_at as EXPIRED."""
    now = timezone.now()
    stale = AnnotationTask.objects.filter(
        status=AnnotationTask.STATUS_ASSIGNED,
        expires_at__lt=now,
    )
    count = stale.update(status=AnnotationTask.STATUS_EXPIRED)
    return count


def get_or_create_task_for_user(user) -> AnnotationTask | None:
    """
    1. Expire stale tasks.
    2. Check if user has existing ASSIGNED task.
    3. Find a clip to assign.
    4. Create and return task, or None if unavailable.
    """
    expire_stale_tasks()

    existing = AnnotationTask.objects.filter(
        user=user,
        status=AnnotationTask.STATUS_ASSIGNED,
    ).select_related("clip__source_video").first()
    if existing:
        return existing

    with transaction.atomic():
        already_seen_clip_ids = AnnotationTask.objects.filter(
            user=user,
            status__in=[
                AnnotationTask.STATUS_SUBMITTED,
                AnnotationTask.STATUS_FLAGGED,
                AnnotationTask.STATUS_SKIPPED,
                AnnotationTask.STATUS_ASSIGNED,
            ]
        ).values_list("clip_id", flat=True)

        currently_held_clip_ids = AnnotationTask.objects.filter(
            status=AnnotationTask.STATUS_ASSIGNED,
            expires_at__gte=timezone.now(),
        ).values_list("clip_id", flat=True)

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
        task.status = AnnotationTask.STATUS_SUBMITTED
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at"])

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

    task.status = status_map[reason]
    task.flag_reason = reason
    task.flag_note = note
    task.completed_at = timezone.now()
    task.save(update_fields=["status", "flag_reason", "flag_note", "completed_at"])

    # Increment annotation count so the clip eventually stops being assigned 
    # to other users after it reaches MAX_ANNOTATIONS_PER_CLIP
    VideoClip.objects.filter(id=task.clip_id).update(
        annotation_count=F("annotation_count") + 1
    )
