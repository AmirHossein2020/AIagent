from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("project", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Task",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("project", models.ForeignKey(to="project.Project", on_delete=django.db.models.deletion.CASCADE, related_name="tasks")),
                ("title", models.CharField(max_length=200)),
                ("priority", models.CharField(max_length=200, choices=[("low", "low"), ("medium", "medium"), ("high", "high")], default='medium')),
                ("due_date", models.DateField(blank=True, null=True)),
                ("status", models.CharField(max_length=200, choices=[("todo", "todo"), ("in_progress", "in_progress"), ("done", "done")], default='todo')),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
