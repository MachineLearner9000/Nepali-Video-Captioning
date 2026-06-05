from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
import json

from .services.assignment import get_or_create_task_for_user, submit_annotation, flag_task
from .models import LabelOption, AnnotationTask


@login_required
def annotate_view(request):
    task = get_or_create_task_for_user(request.user)

    if task is None:
        return redirect("annotations:done")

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
        "task": task,
        "label_options": label_options,
    })


@login_required
def submit_annotation_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    task_id = data.get("task_id")

    try:
        task = AnnotationTask.objects.get(id=task_id, user=request.user,
                                          status=AnnotationTask.STATUS_ASSIGNED)
    except AnnotationTask.DoesNotExist:
        return JsonResponse({"error": "Task not found"}, status=404)

    bg_obj = data.get("background_object", "").strip()
    subject = data.get("subject", "").strip()
    action = data.get("action", "").strip()

    if not all([bg_obj, subject, action]):
        return JsonResponse({"error": "All 3 slots required"}, status=400)

    submit_annotation(task, bg_obj, subject, action)
    return JsonResponse({"ok": True})


@login_required
def skip_clip(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    data = json.loads(request.body)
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
    data = json.loads(request.body)
    reason = data.get("reason", "")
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
