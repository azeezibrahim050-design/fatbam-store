from django.db import migrations, models


def copy_category_names(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    valid_choices = {"Grains", "Seasoning", "Pasta", "Flour", "Oil"}

    for product in Product.objects.select_related("category").all():
        category_name = product.category.name if product.category_id else ""
        product.category_choice = category_name if category_name in valid_choices else ""
        product.save(update_fields=["category_choice"])


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0003_category_product_category"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="category_choice",
            field=models.CharField(
                blank=True,
                choices=[
                    ("Grains", "Grains"),
                    ("Seasoning", "Seasoning"),
                    ("Pasta", "Pasta"),
                    ("Flour", "Flour"),
                    ("Oil", "Oil"),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(copy_category_names, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="product",
            name="category",
        ),
        migrations.DeleteModel(
            name="Category",
        ),
        migrations.RenameField(
            model_name="product",
            old_name="category_choice",
            new_name="category",
        ),
    ]
