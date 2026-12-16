from django.db import migrations


PRODUCTS = [
    ("Long Grain Parboiled Rice", "Premium long grain parboiled rice, clean and ready for everyday meals.", "Grains", "16500.00", 40),
    ("Nigerian Ofada Rice", "Locally grown Ofada rice with a rich, aromatic taste.", "Grains", "8500.00", 25),
    ("Brown Beans", "Clean brown beans, ideal for ewa, akara and family meals.", "Grains", "3200.00", 35),
    ("Black Eyed Beans", "High-quality black-eyed beans sorted for easy cooking.", "Grains", "3000.00", 30),
    ("White Garri", "Fine dry white garri, perfect for soaking or eba.", "Grains", "2500.00", 50),
    ("Yellow Garri", "Palm-oil yellow garri with a smooth, satisfying texture.", "Grains", "2800.00", 45),
    ("Poundo Yam", "Convenient instant yam flour for smooth and stretchy pounded yam.", "Flour", "6500.00", 28),
    ("Semovita", "Premium semolina flour for semo and other swallow dishes.", "Flour", "4200.00", 32),
    ("Wheat Flour", "Versatile wheat flour for baking, baking pastries and flatbreads.", "Flour", "3800.00", 25),
    ("Elubo (Cassava Flour)", "Smooth cassava flour for traditional amala dishes.", "Flour", "3500.00", 24),
    ("Spaghetti", "Family-size spaghetti for quick and filling meals.", "Pasta", "1450.00", 60),
    ("Macaroni", "Quality elbow macaroni for salads and home cooking.", "Pasta", "1800.00", 55),
    ("Palm Oil", "Rich red palm oil, suitable for soups and traditional sauces.", "Oil", "5500.00", 26),
    ("Groundnut Oil", "Clean, light groundnut cooking oil for everyday frying.", "Oil", "6200.00", 22),
    ("Vegetable Oil", "Neutral vegetable cooking oil for frying and baking.", "Oil", "5900.00", 30),
    ("Dry Crayfish", "Cleaned, dried crayfish for rich flavour in soups and sauces.", "Seasoning", "3500.00", 35),
    ("Dried Stockfish", "Premium dried stockfish, ideal for soups and stews.", "Seasoning", "9500.00", 18),
    ("Egusi Seeds", "Ground-ready melon seeds for egusi soup.", "Seasoning", "4800.00", 24),
    ("Ogbono Seeds", "Quality African mango seeds for smooth draw soup.", "Seasoning", "5200.00", 20),
    ("Locust Beans (Iru)", "Traditional fermented locust beans for deep savoury flavour.", "Seasoning", "2200.00", 28),
    ("Dried Cameroon Pepper", "Hot, aromatic dried pepper for soups and stews.", "Seasoning", "1800.00", 40),
    ("Custard", "Creamy vanilla custard powder for a smooth breakfast.", "Flour", "200.00", 10),
]


def seed_products(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    for name, description, category, price, stock in PRODUCTS:
        Product.objects.update_or_create(
            name=name,
            defaults={
                "description": description,
                "category": category,
                "price": price,
                "stock": stock,
                "available": True,
                "vendor": None,
            },
        )


def remove_seeded_products(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Product.objects.filter(name__in=[item[0] for item in PRODUCTS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0005_product_vendor_alter_product_price_productimage"),
    ]

    operations = [
        migrations.RunPython(seed_products, remove_seeded_products),
    ]
