# Generated migration for all 20 features
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('tasks', '0005_task_planned_start'),
    ]

    operations = [
        # Feature 1 — tags
        migrations.AddField(
            model_name='task',
            name='tags',
            field=models.JSONField(blank=True, default=list),
        ),
        # Feature 9 — recurring
        migrations.AddField(
            model_name='task',
            name='repeat',
            field=models.CharField(
                choices=[('none', 'None'), ('daily', 'Daily'), ('weekly', 'Weekly'), ('monthly', 'Monthly')],
                default='none',
                max_length=10
            ),
        ),
        # Feature 12 — notes
        migrations.AddField(
            model_name='task',
            name='notes',
            field=models.TextField(blank=True, default=''),
        ),
        # Feature 13 — deadline suggested
        migrations.AddField(
            model_name='task',
            name='deadline_suggested',
            field=models.BooleanField(default=False),
        ),
        # Feature 16 — shared tasks
        migrations.AddField(
            model_name='task',
            name='shared_with',
            field=models.ManyToManyField(
                blank=True,
                related_name='shared_tasks',
                to=settings.AUTH_USER_MODEL
            ),
        ),
        # Feature 18 — GitHub tracking
        migrations.AddField(
            model_name='task',
            name='github_repo',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='task',
            name='last_commit',
            field=models.CharField(blank=True, default='', max_length=500),
        ),
        migrations.AddField(
            model_name='task',
            name='last_commit_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        # Feature 14 — weekly review
        migrations.CreateModel(
            name='WeeklyReview',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('week_start', models.DateField()),
                ('summary', models.TextField()),
                ('groq_advice', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'unique_together': {('user', 'week_start')},
            },
        ),
        # Feature 19 — complexity history
        migrations.CreateModel(
            name='ComplexityHistory',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('stated', models.IntegerField()),
                ('actual_hours', models.FloatField()),
                ('snoozed', models.IntegerField()),
                ('recorded_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
