from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("course", "0001_initial"),
        ("student", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Enrollment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("course", models.ForeignKey(to="course.Course", on_delete=django.db.models.deletion.CASCADE, related_name="enrollments")),
                ("student", models.ForeignKey(to="student.Student", on_delete=django.db.models.deletion.CASCADE, related_name="enrollments")),
                ("status", models.CharField(max_length=200, choices=[("active", "active"), ("completed", "completed"), ("dropped", "dropped")], default='active')),
                ("enrolled_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
