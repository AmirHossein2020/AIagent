from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("order", "0001_initial"),
        ("product", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="OrderItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order", models.ForeignKey(to="order.Order", on_delete=django.db.models.deletion.CASCADE, related_name="order_items")),
                ("product", models.ForeignKey(to="product.Product", on_delete=django.db.models.deletion.CASCADE, related_name="order_items")),
                ("quantity", models.IntegerField(blank=True, null=True, default=1)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
