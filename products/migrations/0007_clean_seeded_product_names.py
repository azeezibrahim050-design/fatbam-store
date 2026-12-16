from django.db import migrations


def clean_seeded_products(apps, schema_editor):
    Product = apps.get_model("products", "Product")

    bag = Product.objects.filter(name__iexact="bag of rice").first()
    if bag:
        bag.name = "Long Grain Rice (10kg)"
        bag.description = "Clean, premium long grain rice in a convenient 10kg bag."
        bag.category = "Grains"
        bag.price = "16500.00"
        bag.available = True
        bag.save(update_fields=[
            "name",
            "description",
            "category",
            "price",
            "available",
            "updated_at",
        ])

    lowercase_custard = Product.objects.filter(name__iexact="custard").exclude(
        name="Custard"
    )
    if lowercase_custard.count() == 1:
        lowercase_custard.delete()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0006_seed_nigerian_food_products"),
    ]

    operations = [
        migrations.RunPython(clean_seeded_products, noop),
    ]
