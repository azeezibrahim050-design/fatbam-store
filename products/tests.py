from io import BytesIO
from pathlib import Path
import tempfile

from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import CustomUser

from .models import (
    DEFAULT_PRODUCT_IMAGE,
    PRODUCT_IMAGE_MAP,
    Product,
    ProductImage,
)


def image_upload(name, color):
    content = BytesIO()
    Image.new('RGB', (32, 24), color=color).save(content, format='PNG')
    return SimpleUploadedFile(
        name,
        content.getvalue(),
        content_type='image/png',
    )


class StorefrontImageTests(TestCase):
    def test_every_requested_product_has_its_own_image_mapping(self):
        expected = {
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

        self.assertEqual(PRODUCT_IMAGE_MAP, expected)

    def test_missing_product_photo_uses_existing_default_asset(self):
        product = Product(name='A product without a photo')

        self.assertIsNotNone(finders.find(DEFAULT_PRODUCT_IMAGE))
        self.assertEqual(product.storefront_image_url, DEFAULT_PRODUCT_IMAGE)
        self.assertIn('coming soon', product.storefront_image_alt)

    def test_square_product_photos_are_used_for_their_matching_products(self):
        expected = {
            'Palm Oil': 'images/products/palm-oil.webp',
            'Spaghetti': 'images/products/spaghetti.webp',
        }
        for name, image_path in expected.items():
            with self.subTest(name=name):
                product = Product(name=name)
                self.assertEqual(product.storefront_image_url, image_path)

    def test_uploaded_product_photo_is_rendered_in_the_catalogue(self):
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        media_settings = override_settings(MEDIA_ROOT=media.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

        product = Product.objects.create(
            name='Uploaded pantry rice',
            description='Rice with an uploaded product photo.',
            price='2500.00',
            stock=5,
            category='Grains',
        )
        image = ProductImage.objects.create(
            product=product,
            image=image_upload('uploaded-rice.png', 'green'),
            alt_text='Uploaded rice photo',
        )

        response = self.client.get(reverse('product_list'))

        self.assertContains(response, image.image.url)
        self.assertContains(response, 'Uploaded rice photo')
        self.assertContains(
            response,
            reverse('get_product', args=[product.pk]),
        )

    def test_catalogue_cart_form_uses_existing_route_and_respects_stock(self):
        product = Product.objects.create(
            name='Cart test rice',
            description='A sellable product with limited stock.',
            price='2500.00',
            stock=1,
            category='Grains',
        )
        customer = CustomUser.objects.create_user(
            username='catalog-customer@example.com',
            email='catalog-customer@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Customer',
            age=25,
        )
        self.client.force_login(customer)
        add_to_cart_url = reverse('add_to_cart', args=[product.pk])

        listing = self.client.get(reverse('product_list'))

        self.assertContains(listing, f'action="{add_to_cart_url}"')
        self.assertContains(listing, 'name="csrfmiddlewaretoken"')
        self.client.post(add_to_cart_url)
        self.assertEqual(
            self.client.session['cart'],
            {str(product.pk): 1},
        )
        self.client.post(add_to_cart_url)
        self.assertEqual(
            self.client.session['cart'],
            {str(product.pk): 1},
        )


class VendorProductTests(TestCase):
    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        self.media_settings = override_settings(MEDIA_ROOT=self.media.name)
        self.media_settings.enable()
        self.addCleanup(self.media_settings.disable)
        self.vendor = CustomUser.objects.create_user(
            username='vendor@example.com',
            email='vendor@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Vendor',
            age=30,
            role=CustomUser.Role.VENDOR,
            vendor_approved=True,
        )

    def test_vendor_uploads_multiple_images_as_optimized_webp(self):
        self.client.force_login(self.vendor)
        response = self.client.post(
            reverse('create_product'),
            {
                'name': 'Pantry rice',
                'description': 'A quality pantry staple.',
                'price': '2500.00',
                'stock': '12',
                'category': 'Grains',
                'available': 'on',
                'images': [
                    image_upload('front.png', 'red'),
                    image_upload('back.png', 'blue'),
                ],
            },
        )

        product = Product.objects.get(name='Pantry rice')
        images = list(ProductImage.objects.filter(product=product))
        self.assertRedirects(response, reverse('inventory'))
        self.assertEqual(product.vendor, self.vendor)
        self.assertEqual(len(images), 2)
        for product_image in images:
            self.assertTrue(product_image.image.name.endswith('.webp'))
            with Image.open(product_image.image.path) as processed:
                self.assertEqual(processed.format, 'WEBP')
                self.assertLessEqual(max(processed.size), 2000)

        image_path = Path(images[0].image.path)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse('delete_product_image', args=[images[0].pk]),
            )

        self.assertRedirects(
            response,
            reverse('update_product', args=[product.pk]),
        )
        self.assertFalse(image_path.exists())
        self.assertEqual(ProductImage.objects.filter(product=product).count(), 1)

    def test_vendor_cannot_edit_another_vendors_product(self):
        other_vendor = CustomUser.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Other',
            age=31,
            role=CustomUser.Role.VENDOR,
            vendor_approved=True,
        )
        product = Product.objects.create(
            name='Private listing',
            description='Not owned by current seller.',
            price='100.00',
            stock=2,
            category='Grains',
            vendor=other_vendor,
        )
        self.client.force_login(self.vendor)

        response = self.client.get(
            reverse('update_product', args=[product.pk]),
        )

        self.assertEqual(response.status_code, 404)

    def test_customer_cannot_open_vendor_inventory(self):
        customer = CustomUser.objects.create_user(
            username='customer@example.com',
            email='customer@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Customer',
            age=25,
        )
        self.client.force_login(customer)

        response = self.client.get(reverse('inventory'))

        self.assertEqual(response.status_code, 403)

    def test_paused_vendor_products_are_not_publicly_sellable(self):
        self.vendor.vendor_approved = False
        self.vendor.save(update_fields=['vendor_approved'])
        product = Product.objects.create(
            name='Paused seller product',
            description='Should not be visible or purchasable.',
            price='750.00',
            stock=3,
            category='Grains',
            vendor=self.vendor,
        )
        customer = CustomUser.objects.create_user(
            username='customer@example.com',
            email='customer@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Customer',
            age=25,
        )
        self.client.force_login(customer)

        listing = self.client.get(reverse('product_list'))
        add_to_cart = self.client.post(
            reverse('add_to_cart', args=[product.pk]),
        )

        self.assertNotContains(listing, product.name)
        self.assertEqual(add_to_cart.status_code, 404)
        self.assertNotIn(str(product.pk), self.client.session.get('cart', {}))

    def test_invalid_photo_is_rejected(self):
        self.client.force_login(self.vendor)
        response = self.client.post(
            reverse('create_product'),
            {
                'name': 'Bad photo product',
                'description': 'An invalid image should not be stored.',
                'price': '2500.00',
                'stock': '12',
                'category': 'Grains',
                'available': 'on',
                'images': SimpleUploadedFile(
                    'not-an-image.png',
                    b'not an image',
                    content_type='image/png',
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(name='Bad photo product').exists())
