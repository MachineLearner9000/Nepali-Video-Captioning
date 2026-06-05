from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
import csv
from django.utils import timezone
from apps.videos.models import SourceVideo, VideoClip
from apps.annotations.models import AnnotationTask, Annotation
from .decorators import admin_required


from django.contrib.auth import get_user_model
from django.db.models import Count

@admin_required
def dashboard(request):
    context = {
        "total_videos": SourceVideo.objects.count(),
        "pending_videos": SourceVideo.objects.filter(status="pending").count(),
        "done_videos": SourceVideo.objects.filter(status="done").count(),
        "total_clips": VideoClip.objects.filter(is_active=True).count(),
        "total_annotations": Annotation.objects.count(),
        "flagged_count": AnnotationTask.objects.filter(status="flagged").count(),
    }
    
    total_annotations = context["total_annotations"]
    User = get_user_model()
    user_stats = []
    
    if total_annotations > 0:
        annotators = User.objects.annotate(
            annotation_count=Count('annotations')
        ).filter(annotation_count__gt=0).order_by('-annotation_count')
        
        for u in annotators:
            percent = (u.annotation_count / total_annotations) * 100
            user_stats.append({
                'username': u.username,
                'count': u.annotation_count,
                'percent': round(percent, 1)
            })
            
    context["user_stats"] = user_stats
    return render(request, "admin_panel/dashboard.html", context)


@admin_required
def video_detail(request, video_id):
    """Show detailed info for a source video, including processing logs."""
    video = get_object_or_404(SourceVideo, id=video_id)
    logs = video.logs.order_by('-started_at')  # Related name from ProcessingJobLog
    return render(request, "admin_panel/video_detail.html", {
        "video": video,
        "logs": logs,
    })


@admin_required
def video_list(request):
    from apps.videos.services.pipeline import extract_youtube_id
    if request.method == "POST":
        url = request.POST.get("youtube_url", "").strip()
        if not url:
            return render(request, "admin_panel/video_list.html", {"error": "URL required"})
        try:
            yt_id = extract_youtube_id(url)
        except ValueError as e:
            return render(request, "admin_panel/video_list.html", {"error": str(e)})

        if SourceVideo.objects.filter(youtube_url=url).exists():
            return render(request, "admin_panel/video_list.html", {"error": "Video already added"})

        SourceVideo.objects.create(
            youtube_url=url,
            youtube_video_id=yt_id,
            added_by=request.user,
        )
        return redirect("admin_panel:video_list")

    videos = SourceVideo.objects.all().order_by("-created_at")
    return render(request, "admin_panel/video_list.html", {"videos": videos})


from django.db.models import Count, Q
from apps.annotations.services.assignment import MAX_ANNOTATIONS_PER_CLIP

@admin_required
def flagged_list(request):
    # Find clips that have reached MAX annotations but have NO valid (submitted) annotations
    bad_clips = VideoClip.objects.annotate(
        valid_count=Count('tasks', filter=Q(tasks__status='submitted'))
    ).filter(
        annotation_count__gte=MAX_ANNOTATIONS_PER_CLIP,
        valid_count=0
    ).values_list('id', flat=True)

    tasks = (
        AnnotationTask.objects
        .filter(status__in=["flagged", "skipped"], clip_id__in=bad_clips)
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
    task = get_object_or_404(AnnotationTask, id=task_id)
    VideoClip.objects.filter(id=task.clip_id).update(is_active=False)
    task.status = "reviewed_approved"
    task.save(update_fields=["status"])
    return redirect("admin_panel:flagged_list")


@admin_required
def dismiss_flag(request, task_id):
    task = get_object_or_404(AnnotationTask, id=task_id)
    task.status = "reviewed_dismissed"
    task.save(update_fields=["status"])
    return redirect("admin_panel:flagged_list")

@admin_required
def bulk_delete_tasks(request):
    """Delete selected flagged or skipped annotation tasks via POST.
    Expects a list of task IDs named 'task_ids'. After deletion, redirects back to the flagged list.
    """
    if request.method == "POST":
        task_ids = request.POST.getlist('task_ids')
        if task_ids:
            AnnotationTask.objects.filter(id__in=task_ids).delete()
    return redirect('admin_panel:flagged_list')

@admin_required
def force_process(request, video_id):
    import threading
    from apps.videos.services.pipeline import process_next_pending_video
    
    # Run the processing in a background thread to avoid blocking the web request
    t = threading.Thread(target=process_next_pending_video)
    t.start()
    
    return redirect("admin_panel:video_list")


@admin_required
def export_annotations(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="annotations.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Clip URL', 'Start Time', 'End Time', 'User', 
        'Background/Object', 'Subject', 'Action', 'Submitted At'
    ])

    annotations = Annotation.objects.select_related('clip__source_video', 'user').all()
    for ann in annotations:
        writer.writerow([
            ann.clip.youtube_share_url,
            ann.clip.start_time,
            ann.clip.end_time,
            ann.user.username,
            ann.background_object,
            ann.subject,
            ann.action,
            ann.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
        ])

    return response
