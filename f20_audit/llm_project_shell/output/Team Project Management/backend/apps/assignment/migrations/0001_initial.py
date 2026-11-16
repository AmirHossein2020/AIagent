from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("task", "0001_initial"),
        ("team_member", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Assignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("task", models.ForeignKey(to="task.Task", on_delete=django.db.models.deletion.CASCADE, related_name="assignments")),
                ("team_member", models.ForeignKey(to="team_member.TeamMember", on_delete=django.db.models.deletion.CASCADE, related_name="assignments")),
                ("assigned_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
