from django.db import migrations


def add_seasoning_cubes(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Product.objects.update_or_create(
        name="Maggi Seasoning Cubes",
        defaults={
            "description": "A handy pack of savoury seasoning cubes for soups, stews and everyday cooking.",
            "category": "Seasoning",
            "price": "500.00",
            "stock": 40,
            "available": True,
            "vendor": None,
        },
    )


def remove_seasoning_cubes(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Product.objects.filter(name="Maggi Seasoning Cubes").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0007_clean_seeded_product_names"),
    ]

    operations = [
        migrations.RunPython(add_seasoning_cubes, remove_seasoning_cubes),
    ]
