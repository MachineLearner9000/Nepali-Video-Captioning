from django.contrib import admin
from .models import AnnotationTask, Annotation, LabelOption


@admin.register(AnnotationTask)
class AnnotationTaskAdmin(admin.ModelAdmin):
    list_display = ["user", "clip", "status", "assigned_at", "expires_at"]
    list_filter = ["status", "assigned_at"]
    search_fields = ["user__username"]


@admin.register(Annotation)
class AnnotationAdmin(admin.ModelAdmin):
    list_display = ["user", "clip", "background_object", "subject", "action", "submitted_at"]
    list_filter = ["submitted_at"]
    search_fields = ["user__username"]


@admin.register(LabelOption)
class LabelOptionAdmin(admin.ModelAdmin):
    list_display = ["slot", "value", "value_np", "is_active"]
    list_filter = ["slot", "is_active"]
    search_fields = ["value"]
