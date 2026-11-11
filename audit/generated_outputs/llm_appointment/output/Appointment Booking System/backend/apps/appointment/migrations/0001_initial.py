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
                ("start_time", models.DateTimeField()),
                ("end_time", models.DateTimeField()),
                ("status", models.CharField(max_length=200, choices=[("pending", "pending"), ("confirmed", "confirmed"), ("cancelled", "cancelled")])),
                ("service", models.ForeignKey(to="service.Service", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("staff_member", models.ForeignKey(to="staff_member.StaffMember", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("customer", models.ForeignKey(to="customer.Customer", on_delete=django.db.models.deletion.CASCADE, related_name="appointments")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
