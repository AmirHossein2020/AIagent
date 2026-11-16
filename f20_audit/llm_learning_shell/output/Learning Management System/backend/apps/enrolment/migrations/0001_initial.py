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
            name="Enrolment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("student", models.ForeignKey(to="student.Student", on_delete=django.db.models.deletion.CASCADE, related_name="enrolments")),
                ("course", models.ForeignKey(to="course.Course", on_delete=django.db.models.deletion.CASCADE, related_name="enrolments")),
                ("status", models.CharField(max_length=200, choices=[("enrolled", "enrolled"), ("completed", "completed"), ("dropped", "dropped")])),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
