from django.apps import AppConfig


class VideosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.videos"

    def ready(self):
        import os
        if os.environ.get("RUN_MAIN") != "true":
            return
        from .jobs import start_scheduler
        start_scheduler()
