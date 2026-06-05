from django.shortcuts import render
from django.contrib.admin.decorators import staff_member_required


@staff_member_required
def video_list(request):
    from .models import SourceVideo
    videos = SourceVideo.objects.all().order_by("-created_at")
    return render(request, "videos/video_list.html", {"videos": videos})
