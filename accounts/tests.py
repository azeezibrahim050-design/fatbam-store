from django.test import TestCase
from django.urls import reverse

from .models import CustomUser


class RegistrationBoundaryTests(TestCase):
    def setUp(self):
        self.registration_data = {
            'first_name': 'Taylor',
            'last_name': 'Seller',
            'email': 'taylor@example.com',
            'age': 28,
            'phone': '08012345678',
            'password1': 'Safe-marketplace-Password-27!',
            'password2': 'Safe-marketplace-Password-27!',
        }

    def test_vendor_registration_is_pending_and_not_staff(self):
        response = self.client.post(
            reverse('register'),
            {**self.registration_data, 'role': CustomUser.Role.VENDOR},
        )

        user = CustomUser.objects.get(email='taylor@example.com')
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(user.role, CustomUser.Role.VENDOR)
        self.assertFalse(user.vendor_approved)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_public_registration_cannot_assign_admin_role(self):
        response = self.client.post(
            reverse('register'),
            {**self.registration_data, 'role': CustomUser.Role.ADMIN},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(email='taylor@example.com').exists())

    def test_vendor_approval_requires_marketplace_admin(self):
        vendor = CustomUser.objects.create_user(
            username='vendor@example.com',
            email='vendor@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Vendor',
            age=30,
            role=CustomUser.Role.VENDOR,
        )
        self.client.force_login(vendor)

        response = self.client.post(
            reverse('approve_vendor', args=[vendor.pk]),
        )

        vendor.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertFalse(vendor.vendor_approved)

    def test_admin_can_approve_vendor(self):
        admin = CustomUser.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Admin',
            age=40,
        )
        vendor = CustomUser.objects.create_user(
            username='pending@example.com',
            email='pending@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Pending',
            age=30,
            role=CustomUser.Role.VENDOR,
        )
        self.client.force_login(admin)

        response = self.client.post(
            reverse('approve_vendor', args=[vendor.pk]),
        )

        vendor.refresh_from_db()
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(vendor.vendor_approved)

    def test_admin_dashboard_lists_pending_vendor_applications(self):
        admin = CustomUser.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Admin',
            age=40,
        )
        vendor = CustomUser.objects.create_user(
            username='pending@example.com',
            email='pending@example.com',
            password='Safe-marketplace-Password-27!',
            first_name='Pending',
            age=30,
            role=CustomUser.Role.VENDOR,
        )
        self.client.force_login(admin)

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, vendor.email)
        self.assertContains(response, 'Approve')
