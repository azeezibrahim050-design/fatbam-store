from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import CustomUser
from products.models import Product

from .models import Order, OrderItem


class CheckoutBoundaryTests(TestCase):
    def setUp(self):
        self.customer = CustomUser.objects.create_user(
            username='customer@example.com',
            email='customer@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Customer',
            age=25,
        )
        self.vendor = CustomUser.objects.create_user(
            username='vendor@example.com',
            email='vendor@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Vendor',
            age=31,
            role=CustomUser.Role.VENDOR,
            vendor_approved=True,
        )
        self.product = Product.objects.create(
            name='Olive oil',
            description='Cooking oil.',
            price='1250.00',
            stock=5,
            category='Oil',
            vendor=self.vendor,
        )

    def test_checkout_creates_order_and_decrements_inventory(self):
        self.client.force_login(self.customer)
        session = self.client.session
        session['cart'] = {str(self.product.pk): 2}
        session.save()

        response = self.client.post(
            reverse('checkout'),
            {'delivery_address': '12 Market Road'},
        )

        order = Order.objects.get(customer=self.customer)
        self.product.refresh_from_db()
        self.assertRedirects(
            response,
            reverse('order_success', args=[order.pk]),
        )
        self.assertEqual(order.total_price, Decimal('2500.00'))
        self.assertEqual(order.items.get().quantity, 2)
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.client.session.get('cart'), {})

    def test_vendor_cannot_checkout_as_customer(self):
        self.client.force_login(self.vendor)
        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 403)

    @override_settings(CHECKOUT_ENABLED=False)
    def test_checkout_is_disabled_without_a_payment_path(self):
        self.client.force_login(self.customer)
        session = self.client.session
        session['cart'] = {str(self.product.pk): 1}
        session.save()

        response = self.client.post(
            reverse('checkout'),
            {'delivery_address': '12 Market Road'},
        )

        self.product.refresh_from_db()
        self.assertRedirects(response, reverse('cart'))
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.product.stock, 5)

    def test_vendor_order_list_only_contains_their_own_order_items(self):
        other_vendor = CustomUser.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Other',
            age=32,
            role=CustomUser.Role.VENDOR,
            vendor_approved=True,
        )
        other_product = Product.objects.create(
            name='Other seller beans',
            description='Another shop item.',
            price='500.00',
            stock=4,
            category='Grains',
            vendor=other_vendor,
        )
        order = Order.objects.create(
            customer=self.customer,
            total_price='1750.00',
            delivery_address='Private delivery address',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            quantity=1,
            price=self.product.price,
        )
        OrderItem.objects.create(
            order=order,
            product=other_product,
            quantity=1,
            price=other_product.price,
        )
        self.client.force_login(self.vendor)

        response = self.client.get(reverse('order_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertNotContains(response, other_product.name)
        self.assertNotContains(response, 'Private delivery address')
        row = response.context['order_rows'][0]
        self.assertEqual(len(row['items']), 1)
        self.assertEqual(row['subtotal'], Decimal('1250.00'))
