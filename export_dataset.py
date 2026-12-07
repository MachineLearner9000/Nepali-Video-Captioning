import os
import django
import pandas as pd

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "apps.config.settings")
django.setup()

from apps.annotations.models import Annotation


def export():
    annotations = Annotation.objects.select_related(
        "clip", "clip__source_video"
    ).all()
    print(f"Total Completed Annotations in DB: {annotations.count()}")

    rows = []
    for a in annotations:
        rows.append(
            {
                "annotation_id": str(a.id),
                "clip_id": str(a.clip.id),
                "youtube_url": a.clip.source_video.youtube_url,
                "start_time": a.clip.start_time,
                "end_time": a.clip.end_time,
                "duration": a.clip.duration,
                "slot_1_background_object": a.background_object,
                "slot_2_subject": a.subject,
                "slot_3_action": a.action,
                "submitted_at": a.submitted_at,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv("final_train_dataset.csv", index=False)
    print("Exported successfully to 'final_train_dataset.csv'.")


if __name__ == "__main__":
    export()
