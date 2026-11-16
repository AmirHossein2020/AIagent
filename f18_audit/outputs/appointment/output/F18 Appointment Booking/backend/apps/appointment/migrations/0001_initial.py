from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("customer", "0001_initial"),
        ("service", "0001_initial"),
        ("staff_member", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Appointment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("customer", models.ForeignKey(to="customer.Customer", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("service", models.ForeignKey(to="service.Service", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("staff_member", models.ForeignKey(to="staff_member.StaffMember", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("status", models.CharField(max_length=200, choices=[("scheduled", "scheduled"), ("completed", "completed"), ("cancelled", "cancelled")], default='scheduled')),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
