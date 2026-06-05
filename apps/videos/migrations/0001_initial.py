# Generated migration
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SourceVideo',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('youtube_url', models.URLField(max_length=512, unique=True)),
                ('youtube_video_id', models.CharField(db_index=True, max_length=20)),
                ('title', models.CharField(blank=True, max_length=512)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('processing', 'Processing'), ('done', 'Done'), ('failed', 'Failed')], default='pending', max_length=20)),
                ('error_message', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                ('added_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='VideoClip',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('start_time', models.FloatField()),
                ('end_time', models.FloatField()),
                ('duration', models.FloatField()),
                ('scene_index', models.PositiveIntegerField()),
                ('annotation_count', models.PositiveIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('source_video', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='clips', to='videos.sourcevideo')),
            ],
            options={'ordering': ['source_video', 'scene_index']},
        ),
        migrations.CreateModel(
            name='ProcessingJobLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('clips_found', models.PositiveIntegerField(default=0)),
                ('clips_pruned', models.PositiveIntegerField(default=0)),
                ('clips_saved', models.PositiveIntegerField(default=0)),
                ('success', models.BooleanField(default=False)),
                ('log_output', models.TextField(blank=True)),
                ('source_video', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='logs', to='videos.sourcevideo')),
            ],
        ),
        migrations.AddConstraint(
            model_name='videoclip',
            constraint=models.CheckConstraint(check=models.Q(('duration__gte', 3.0), ('duration__lte', 10.0)), name='clip_duration_3_to_10'),
        ),
        migrations.AddIndex(
            model_name='videoclip',
            index=models.Index(fields=['source_video'], name='videos_vide_source__idx'),
        ),
    ]
