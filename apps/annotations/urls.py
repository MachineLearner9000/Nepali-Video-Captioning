from django.urls import path
from . import views

app_name = "annotations"
urlpatterns = [
    path("", views.annotate_view, name="annotate"),
    path("submit/", views.submit_annotation_view, name="submit"),
    path("skip/", views.skip_clip, name="skip"),
    path("flag/", views.flag_clip, name="flag"),
    path("done/", views.done_view, name="done"),
]
