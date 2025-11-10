from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tasks", "0005_task_updated_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="description",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="project",
            name="due_at",
            field=models.DateTimeField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name="project",
            name="priority",
            field=models.IntegerField(choices=[(1, "Low"), (2, "Med"), (3, "High"), (4, "Urgent")], default=2),
        ),
        migrations.AddField(
            model_name="project",
            name="done",
            field=models.BooleanField(default=False),
        ),
    ]

