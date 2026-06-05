# Generated migration
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('videos', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='LabelOption',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('slot', models.CharField(choices=[('background_object', 'Background & Object'), ('subject', 'Subject'), ('action', 'Action')], max_length=30)),
                ('value', models.CharField(max_length=100)),
                ('value_np', models.CharField(blank=True, max_length=200)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['slot', 'value'], 'unique_together': {('slot', 'value')}},
        ),
        migrations.CreateModel(
            name='AnnotationTask',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('status', models.CharField(choices=[('assigned', 'Assigned'), ('submitted', 'Submitted'), ('expired', 'Expired'), ('skipped', 'Skipped'), ('flagged', 'Flagged')], default='assigned', max_length=20)),
                ('assigned_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField()),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('flag_reason', models.CharField(blank=True, max_length=50)),
                ('flag_note', models.TextField(blank=True)),
                ('clip', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tasks', to='videos.videoclip')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tasks', to='auth.user')),
            ],
        ),
        migrations.CreateModel(
            name='Annotation',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('background_object', models.CharField(max_length=100)),
                ('subject', models.CharField(max_length=100)),
                ('action', models.CharField(max_length=100)),
                ('note', models.TextField(blank=True)),
                ('submitted_at', models.DateTimeField(auto_now_add=True)),
                ('clip', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='annotations', to='videos.videoclip')),
                ('task', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='annotation', to='annotations.annotationtask')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='annotations', to='auth.user')),
            ],
        ),
        migrations.AddIndex(
            model_name='annotationtask',
            index=models.Index(fields=['status'], name='annotations_annota_status_idx'),
        ),
        migrations.AddIndex(
            model_name='annotationtask',
            index=models.Index(fields=['expires_at'], name='annotations_annota_expires_idx'),
        ),
        migrations.AddIndex(
            model_name='annotationtask',
            index=models.Index(fields=['user', 'status'], name='annotations_annota_user_id_s_idx'),
        ),
        migrations.AddIndex(
            model_name='annotation',
            index=models.Index(fields=['clip'], name='annotations_annota_clip_id_idx'),
        ),
        migrations.AddIndex(
            model_name='annotation',
            index=models.Index(fields=['user'], name='annotations_annota_user_id_27_idx'),
        ),
    ]
