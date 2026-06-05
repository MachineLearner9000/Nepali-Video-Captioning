import logging
from django_apscheduler.jobstores import DjangoJobStore
from apscheduler.schedulers.background import BackgroundScheduler

from .services.pipeline import process_next_pending_video
from apps.annotations.services.assignment import expire_stale_tasks

logger = logging.getLogger(__name__)


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_jobstore(DjangoJobStore(), "default")

    scheduler.add_job(
        process_next_pending_video,
        trigger="interval",
        minutes=5,
        id="process_pending_video",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=60,
    )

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
