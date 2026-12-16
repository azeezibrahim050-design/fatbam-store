from functools import lru_cache

from django.db import models
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.validators import MinValueValidator
from PIL import Image, UnidentifiedImageError


PRODUCT_IMAGE_MAP = {
    'maggi seasoning cubes': 'images/products/maggi.webp',
    'custard': 'images/products/custard.webp',
    'dried cameroon pepper': 'images/products/cameroon-pepper.webp',
    'locust beans (iru)': 'images/products/iru.webp',
    'ogbono seeds': 'images/products/ogbono.webp',
    'egusi seeds': 'images/products/egusi.webp',
    'dried stockfish': 'images/products/stockfish.webp',
    'dry crayfish': 'images/products/crayfish.webp',
    'vegetable oil': 'images/products/vegetable-oil.webp',
    'groundnut oil': 'images/products/groundnut-oil.webp',
    'palm oil': 'images/products/palm-oil.webp',
    'macaroni': 'images/products/macaroni.webp',
    'spaghetti': 'images/products/spaghetti.webp',
    'elubo (cassava flour)': 'images/products/elubo.webp',
    'wheat flour': 'images/products/wheat-flour.webp',
    'semovita': 'images/products/semovita.webp',
    'poundo yam': 'images/products/poundo-yam.webp',
    'yellow garri': 'images/products/yellow-garri.webp',
    'white garri': 'images/products/white-garri.webp',
    'black eyed beans': 'images/products/black-eyed-beans.webp',
    'brown beans': 'images/products/brown-beans.webp',
    'nigerian ofada rice': 'images/products/ofada-rice.webp',
    'long grain parboiled rice': 'images/products/parboiled-rice.webp',
    'long grain rice (10kg)': 'images/products/long-grain-rice.webp',
}
DEFAULT_PRODUCT_IMAGE = 'images/products/default-product.svg'


@lru_cache(maxsize=32)
def _has_valid_storefront_image(image_path):
    image_file = finders.find(image_path)
    if not image_file:
        return False
    try:
        with Image.open(image_file) as image:
            return image.format == 'WEBP' and image.size == (600, 600)
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        return False


class Category(models.TextChoices):
    GRAINS = "Grains", "Grains"
    SEASONING = "Seasoning", "Seasoning"
    PASTA = "Pasta", "Pasta"
    FLOUR = "Flour", "Flour"
    OIL = "Oil", "Oil"


class Product(models.Model):
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        blank=True,
    )

    name = models.CharField(max_length=100)

    description = models.TextField()

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )

    stock = models.PositiveIntegerField()

    available = models.BooleanField(default=True)

    vendor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.name} (₦{self.price})'

    @property
    def primary_image(self):
        return self.images.first()

    @property
    def storefront_image_url(self):
        image_path = PRODUCT_IMAGE_MAP.get(self.name.casefold())
        if image_path and _has_valid_storefront_image(image_path):
            return image_path
        return DEFAULT_PRODUCT_IMAGE

    @property
    def storefront_image_alt(self):
        if self.storefront_image_url == DEFAULT_PRODUCT_IMAGE:
            return f'Product photo coming soon for {self.name}'
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='products/%Y/%m/')
    alt_text = models.CharField(max_length=150, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'Image for {self.product.name}'
