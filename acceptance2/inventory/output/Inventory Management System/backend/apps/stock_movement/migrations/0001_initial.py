from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("product", "0001_initial"),
        ("supplier", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="StockMovement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("product", models.ForeignKey(to="product.Product", on_delete=django.db.models.deletion.CASCADE, related_name="stock_movements")),
                ("supplier", models.ForeignKey(to="supplier.Supplier", on_delete=django.db.models.deletion.CASCADE, related_name="stock_movements")),
                ("quantity", models.IntegerField()),
                ("movement_type", models.CharField(max_length=200, choices=[("in", "in"), ("out", "out")])),
                ("timestamp", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
