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
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("priority", models.CharField(max_length=200, choices=[("low", "low"), ("medium", "medium"), ("high", "high"), ("critical", "critical")])),
                ("due_date", models.DateField(blank=True, null=True)),
                ("project", models.ForeignKey(to="project.Project", on_delete=django.db.models.deletion.CASCADE, related_name="tasks")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
