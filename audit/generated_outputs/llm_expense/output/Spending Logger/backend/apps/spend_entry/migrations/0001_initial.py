from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("payment_method", "0001_initial"),
        ("spend_type", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="SpendEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("occurred_at", models.DateTimeField()),
                ("spend_type", models.ForeignKey(to="spend_type.SpendType", on_delete=django.db.models.deletion.CASCADE, related_name="spend_entries")),
                ("payment_method", models.ForeignKey(to="payment_method.PaymentMethod", on_delete=django.db.models.deletion.CASCADE, related_name="spend_entries")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
