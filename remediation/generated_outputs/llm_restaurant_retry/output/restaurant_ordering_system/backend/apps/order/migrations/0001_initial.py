from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("customer", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Order",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("customer", models.ForeignKey(to="customer.Customer", on_delete=django.db.models.deletion.CASCADE, related_name="orders")),
                ("status", models.CharField(max_length=200, choices=[("pending", "pending"), ("preparing", "preparing"), ("ready", "ready"), ("completed", "completed"), ("cancelled", "cancelled")])),
                ("order_date", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
