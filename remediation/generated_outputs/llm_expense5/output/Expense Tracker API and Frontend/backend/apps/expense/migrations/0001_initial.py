from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("category", "0001_initial"),
        ("payment_method", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Expense",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("description", models.TextField()),
                ("amount", models.DecimalField(max_digits=12, decimal_places=2)),
                ("spent_date", models.DateField()),
                ("recorded_at", models.DateTimeField()),
                ("category", models.ForeignKey(to="category.Category", on_delete=django.db.models.deletion.CASCADE, related_name="expenses")),
                ("payment_method", models.ForeignKey(to="payment_method.PaymentMethod", on_delete=django.db.models.deletion.CASCADE, related_name="expenses")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
