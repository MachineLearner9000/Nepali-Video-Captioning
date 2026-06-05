from django.urls import path
from . import views

app_name = "admin_panel"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("videos/", views.video_list, name="video_list"),
    path("videos/<str:video_id>/", views.video_detail, name="video_detail"),
    path("flagged/", views.flagged_list, name="flagged_list"),
    path("flagged/bulk-delete/", views.bulk_delete_tasks, name="bulk_delete_tasks"),
    path("flagged/<str:task_id>/", views.review_task, name="review_task"),
    path("flagged/<str:task_id>/approve/", views.approve_flag, name="approve_flag"),
    path("flagged/<str:task_id>/dismiss/", views.dismiss_flag, name="dismiss_flag"),
    path("videos/<str:video_id>/process/", views.force_process, name="force_process"),
    path("export/", views.export_annotations, name="export_annotations"),
]
