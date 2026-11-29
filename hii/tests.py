from django.contrib.auth.models import User
from django.contrib.admin.sites import AdminSite
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from django.urls import reverse
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock
from urllib.parse import urlencode

from .admin import BookingAdmin, PlacedOrderAdmin
from .models import Booking, Contact, DeliveryPartner, MenuItem, OfferUsage, Order, PlacedOrder
from .views import get_menu_offer_lookup


class AuthFlowTests(TestCase):
    def test_signup_creates_account_and_logs_user_in(self):
        response = self.client.post(reverse('signup'), {
            'full_name': 'Divya Jyoti',
            'email': 'divya@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        }, follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertTrue(User.objects.filter(email='divya@example.com').exists())
        self.assertEqual(response.context['user'].email, 'divya@example.com')

    def test_signup_account_can_log_in_with_same_email_and_password(self):
        self.client.post(reverse('signup'), {
            'full_name': 'Divya Jyoti',
            'email': 'divya@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        }, follow=True)

        self.client.logout()

        response = self.client.post(reverse('login'), {
            'username': 'divya@example.com',
            'password': 'StrongPass123!',
        }, follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertEqual(response.context['user'].email, 'divya@example.com')

    def test_login_accepts_email_address(self):
        user = User.objects.create_user(
            username='divyajyoti',
            email='divya@example.com',
            password='StrongPass123!',
        )

        response = self.client.post(reverse('login'), {
            'username': 'divya@example.com',
            'password': 'StrongPass123!',
        }, follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertEqual(response.context['user'], user)

    def test_login_accepts_username_case_insensitively(self):
        user = User.objects.create_user(
            username='divyajyoti',
            email='divya@example.com',
            password='StrongPass123!',
        )

        response = self.client.post(reverse('login'), {
            'username': 'DIVYAJYOTI',
            'password': 'StrongPass123!',
        }, follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertEqual(response.context['user'], user)

    def test_login_rejects_admin_account_on_frontend(self):
        User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='StrongPass123!',
            is_staff=True,
        )

        response = self.client.post(reverse('login'), {
            'username': 'admin',
            'password': 'StrongPass123!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Admin account is not allowed on this login page.')

    def test_signup_shows_duplicate_email_error(self):
        User.objects.create_user(
            username='existinguser',
            email='divya@example.com',
            password='StrongPass123!',
        )

        response = self.client.post(reverse('signup'), {
            'full_name': 'Divya Jyoti',
            'email': 'divya@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertContains(response, 'This email is already registered.')

    def test_signup_allows_single_name(self):
        response = self.client.post(reverse('signup'), {
            'full_name': 'Sharma',
            'email': 'sharma@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertRedirects(response, reverse('index'))

    def test_signup_rejects_initial_in_full_name(self):
        response = self.client.post(reverse('signup'), {
            'full_name': 'Sharma G',
            'email': 'sharmag@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertRedirects(response, reverse('index'))

    def test_signup_rejects_weak_password(self):
        response = self.client.post(reverse('signup'), {
            'full_name': 'Divya Jyoti',
            'email': 'divya2@example.com',
            'password1': 'onlytext',
            'password2': 'onlytext',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password must include at least one number.')

    def test_signup_rejects_password_without_number(self):
        response = self.client.post(reverse('signup'), {
            'full_name': 'Divya Jyoti',
            'email': 'divyajyoti@example.com',
            'password1': 'Onlyletters',
            'password2': 'Onlyletters',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password must include at least one number.')


class StorefrontFlowTests(TestCase):
    def setUp(self):
        self.menu_item = MenuItem.objects.create(
            name='Veg Biryani',
            description='Fragrant rice with spices.',
            price=250,
            category='main',
        )
        self.user = User.objects.create_user(
            username='rahulsharma',
            email='rahul@example.com',
            password='StrongPass123!',
            first_name='Rahul',
            last_name='Sharma',
        )
        self.admin_named_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='StrongPass123!',
        )

    def test_contact_form_submission_works(self):
        response = self.client.post(reverse('contact'), {
            'name': 'Rahul',
            'email': 'rahul@example.com',
            'message': 'Please call me back.',
        }, follow=True)

        self.assertRedirects(response, reverse('contact'))
        self.assertTrue(Contact.objects.filter(email='rahul@example.com').exists())
        self.assertContains(response, 'Message sent successfully!')

    def test_happy_hours_offer_allows_two_uses_per_user_then_cools_down(self):
        self.client.force_login(self.user)

        active_time = datetime(2026, 5, 20, 17, 30, tzinfo=dt_timezone.utc)
        with mock.patch('hii.views.timezone.localtime', return_value=active_time):
            first_response = self.client.get(reverse('activate_happy_hours'), follow=True)
            second_response = self.client.get(reverse('activate_happy_hours'), follow=True)
            third_response = self.client.get(reverse('activate_happy_hours'), follow=True)

        usage = OfferUsage.objects.get(user=self.user, offer_code=OfferUsage.OFFER_HAPPY_HOURS)
        self.assertEqual(usage.activation_count, 2)
        self.assertIsNotNone(usage.cooldown_until)
        self.assertContains(first_response, '1 more time')
        self.assertContains(second_response, '2-use limit')
        self.assertContains(third_response, 'temporarily unavailable')

    def test_happy_hours_offer_cannot_activate_outside_5_to_7_pm(self):
        self.client.force_login(self.user)

        inactive_time = datetime(2026, 5, 20, 15, 30, tzinfo=dt_timezone.utc)
        with mock.patch('hii.views.timezone.localtime', return_value=inactive_time):
            response = self.client.get(reverse('activate_happy_hours'), follow=True)

        self.assertContains(response, 'This offer can only be activated between 5:00 PM and 7:00 PM.')
        self.assertFalse(
            OfferUsage.objects.filter(user=self.user, offer_code=OfferUsage.OFFER_HAPPY_HOURS).exists()
        )

    def test_free_delivery_offer_requires_login(self):
        response = self.client.get(reverse('activate_free_delivery'), follow=True)

        self.assertRedirects(response, reverse('login') + '?' + urlencode({'next': reverse('activate_free_delivery')}))
        self.assertContains(response, 'Please login first to use this offer.')

    def test_add_to_cart_requires_login(self):
        response = self.client.get(reverse('add_to_cart', args=[self.menu_item.id]), follow=True)

        login_url = reverse('login') + '?' + urlencode({'next': reverse('add_to_cart', args=[self.menu_item.id])})
        self.assertRedirects(response, login_url)
        self.assertEqual(Order.objects.filter(status=Order.STATUS_CART).count(), 0)
        self.assertContains(response, 'Please login first to add items to your cart.')

    def test_add_to_cart_assigns_logged_in_user_to_order(self):
        self.client.force_login(self.user)

        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        order = Order.objects.get(status=Order.STATUS_CART)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.customer_name(), 'Rahul Sharma')

    def test_logout_get_logs_user_out_and_redirects_to_login(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('logout'), follow=True)

        self.assertRedirects(response, reverse('login'))
        home_response = self.client.get(reverse('index'))
        self.assertFalse(home_response.context['user'].is_authenticated)

    def test_update_cart_quantity_changes_saved_quantity(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))
        order = Order.objects.get(status=Order.STATUS_CART)

        self.client.post(reverse('update_cart_quantity', args=[self.menu_item.id, 'increase']))
        order.refresh_from_db()
        self.assertEqual(order.quantity, 2)

        self.client.post(reverse('update_cart_quantity', args=[self.menu_item.id, 'decrease']))
        order.refresh_from_db()
        self.assertEqual(order.quantity, 1)

    def test_cart_checkout_moves_items_into_orders_model(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))
        expected_total_price = get_menu_offer_lookup()[self.menu_item.id]['offer_price']

        response = self.client.post(reverse('cart'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'area': 'connaught place',
            'payment_method': 'cod',
            'address': 'Block A, Building 12',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'order_success.html')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_CART).count(), 0)
        self.assertEqual(Order.objects.filter(status=Order.STATUS_PLACED).count(), 1)
        placed_order = Order.objects.get(status=Order.STATUS_PLACED)
        self.assertEqual(placed_order.delivery_name, 'Rahul Sharma')
        self.assertEqual(placed_order.delivery_email, 'rahul@example.com')
        self.assertEqual(placed_order.delivery_phone, '9876543210')
        self.assertEqual(placed_order.delivery_address, 'Block A, Building 12, Connaught Place, New Delhi')
        self.assertEqual(placed_order.payment_method, Order.PAYMENT_COD)
        self.assertEqual(placed_order.approval_status, Order.APPROVAL_PENDING)
        self.assertFalse(placed_order.delivery_agent_name)
        self.assertFalse(placed_order.delivery_agent_phone)
        self.assertFalse(placed_order.delivery_agent_vehicle)
        self.assertEqual(placed_order.estimated_delivery_minutes, 0)
        self.assertIsNone(placed_order.estimated_delivery_time)
        self.assertEqual(placed_order.delivery_status, 'Awaiting admin approval.')
        self.assertFalse(placed_order.completed)
        self.assertTrue(placed_order.order_code)
        self.assertEqual(placed_order.total_price, expected_total_price)
        self.assertEqual(placed_order.order_total, expected_total_price + 40)
        self.assertContains(response, 'Awaiting Admin Approval')
        self.assertContains(response, 'Pending')
        self.assertContains(response, 'Your order is waiting for admin approval.')
        self.assertContains(response, 'Cash on Delivery')

    def test_cart_uses_menu_offer_price_for_discounted_items(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('add_to_cart', args=[self.menu_item.id]), follow=True)

        cart_item = response.context['cart'][0]
        expected_offer_price = get_menu_offer_lookup()[self.menu_item.id]['offer_price']
        self.assertEqual(cart_item.item.offer_price, expected_offer_price)
        self.assertLess(cart_item.item.offer_price, cart_item.item.price)
        self.assertEqual(cart_item.line_total, expected_offer_price)
        self.assertEqual(response.context['subtotal'], expected_offer_price)
        self.assertEqual(response.context['total'], expected_offer_price + 40)
        self.assertContains(response, 'Unit Price:')
        self.assertContains(response, f'Rs {expected_offer_price}')

    def test_happy_hours_discount_does_not_apply_outside_5_to_7_pm(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        session = self.client.session
        session['happy_hours_discount_active'] = True
        session.save()

        inactive_time = datetime(2026, 5, 20, 15, 30, tzinfo=dt_timezone.utc)
        with mock.patch('hii.views.timezone.localtime', return_value=inactive_time):
            response = self.client.get(reverse('cart'))

        expected_offer_price = get_menu_offer_lookup()[self.menu_item.id]['offer_price']
        self.assertEqual(response.context['subtotal'], expected_offer_price)
        self.assertFalse(response.context['happy_hours_active'])

    @mock.patch('hii.views.create_phonepe_payment_url', return_value='https://pay.phonepe.com/test')
    def test_phonepe_checkout_redirects_to_gateway(self, mocked_payment_url):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        response = self.client.post(reverse('cart'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'area': 'connaught place',
            'payment_method': 'upi',
            'address': 'Block A, Building 12',
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], 'https://pay.phonepe.com/test')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_PLACED).count(), 0)
        session = self.client.session
        self.assertEqual(session['phonepe_pending_checkout']['payment_method'], Order.PAYMENT_UPI)
        self.assertEqual(session['phonepe_pending_checkout']['upi_id'], '')
        mocked_payment_url.assert_called_once()

    def test_cart_checkout_rejects_phone_number_longer_than_10_digits(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        response = self.client.post(reverse('cart'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '98765432101',
            'area': 'connaught place',
            'payment_method': 'cod',
            'address': 'Block A, Building 12',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Phone number cannot be more than 10 digits.')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_PLACED).count(), 0)

    def test_authenticated_checkout_is_saved_with_user_in_orders(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        self.client.post(reverse('cart'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'area': 'connaught place',
            'payment_method': 'cod',
            'address': 'Block A, Building 12',
        })

        placed_order = Order.objects.get(status=Order.STATUS_PLACED)
        self.assertEqual(placed_order.user, self.user)
        self.assertEqual(placed_order.payment_method, Order.PAYMENT_COD)
        self.assertEqual(placed_order.approval_status, Order.APPROVAL_PENDING)
        self.assertFalse(placed_order.completed)

    def test_admin_named_user_cannot_add_to_cart(self):
        self.client.force_login(self.admin_named_user)

        response = self.client.get(reverse('add_to_cart', args=[self.menu_item.id]), follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertContains(response, 'Admin user cannot access order features.')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_CART).count(), 0)

    def test_admin_named_user_cannot_checkout(self):
        Order.objects.create(
            item=self.menu_item,
            user=self.admin_named_user,
            session_key='admin-session',
            quantity=1,
            status=Order.STATUS_CART,
        )
        session = self.client.session
        session['session_key'] = 'admin-session'
        session.save()
        self.client.force_login(self.admin_named_user)

        response = self.client.post(reverse('cart'), {
            'name': 'Admin User',
            'email': 'admin@example.com',
            'phone': '9876543210',
            'area': 'connaught place',
            'payment_method': 'cod',
            'address': 'Block A, Building 12',
        }, follow=True)

        self.assertRedirects(response, reverse('index'))
        self.assertContains(response, 'Admin user cannot access order features.')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_PLACED).count(), 0)


    def test_cart_checkout_rejects_short_building_address(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_to_cart', args=[self.menu_item.id]))

        response = self.client.post(reverse('cart'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'area': 'connaught place',
            'payment_method': 'cod',
            'address': 'A',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter building number or street details.')
        self.assertEqual(Order.objects.filter(status=Order.STATUS_PLACED).count(), 0)

    def test_homepage_booking_form_creates_booking(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('index'), {
            'form_source': 'home_booking',
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'guests': 4,
            'date': '2026-03-25',
            'time': '19:30',
            'special_requests': 'Window seat if available',
        }, follow=True)

        self.assertRedirects(response, reverse('index') + '#table-booking', fetch_redirect_response=False)
        self.assertTrue(Booking.objects.filter(email='rahul@example.com').exists())

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='restaurant@example.com',
    )
    def test_booking_admin_confirmation_sends_email(self):
        booking = Booking.objects.create(
            name='Rahul Sharma',
            email='rahul@example.com',
            phone='9876543210',
            date=datetime(2026, 5, 22).date(),
            time=datetime(2026, 5, 22, 18, 30).time(),
            guests=4,
        )
        booking.status = Booking.STATUS_CONFIRMED

        BookingAdmin(Booking, AdminSite()).save_model(None, booking, None, True)

        booking.refresh_from_db()
        self.assertRegex(booking.booking_id, r'^TR\d{4}$')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(booking.booking_id, mail.outbox[0].body)
        self.assertIn('22 May 2026', mail.outbox[0].body)
        self.assertIn('06:30 PM', mail.outbox[0].body)

    def test_homepage_booking_requires_login(self):
        response = self.client.post(reverse('index'), {
            'form_source': 'home_booking',
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'guests': 4,
            'date': '2026-03-25',
            'time': '19:30',
            'special_requests': 'Window seat if available',
        }, follow=True)

        login_url = reverse('login') + '?' + urlencode({'next': reverse('index') + '#table-booking'})
        self.assertRedirects(response, login_url)
        self.assertContains(response, 'Please login first to book a table.')
        self.assertFalse(Booking.objects.filter(email='rahul@example.com').exists())

    def test_my_orders_page_shows_pending_order_status(self):
        Order.objects.create(
            item=self.menu_item,
            user=self.user,
            quantity=1,
            total_price=250,
            order_total=290,
            session_key='user-order',
            status=Order.STATUS_PLACED,
            approval_status=Order.APPROVAL_PENDING,
            order_code='ORD-PENDING01',
            delivery_name='Rahul Sharma',
            delivery_email='rahul@example.com',
            delivery_phone='9876543210',
            delivery_address='Block A, Connaught Place, New Delhi',
            delivery_status='Awaiting admin approval.',
            placed_at=datetime(2026, 4, 7, 9, 30, tzinfo=dt_timezone.utc),
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('my_orders'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ORD-PENDING01')
        self.assertContains(response, 'Pending Approval')
        self.assertContains(response, 'Awaiting admin approval.')
        self.assertContains(response, '07 Apr 2026, 03:00 PM')
        self.assertContains(response, 'Cash on Delivery')

    def test_my_orders_status_endpoint_returns_latest_order_data(self):
        Order.objects.create(
            item=self.menu_item,
            user=self.user,
            quantity=1,
            total_price=250,
            order_total=290,
            session_key='user-order-json',
            status=Order.STATUS_PLACED,
            approval_status=Order.APPROVAL_ACCEPTED,
            order_code='ORD-LIVE001',
            delivery_name='Rahul Sharma',
            delivery_email='rahul@example.com',
            delivery_phone='9876543210',
            delivery_address='Block A, Connaught Place, New Delhi',
            delivery_status='Order accepted by admin. Rider is on the way.',
            placed_at=datetime(2026, 4, 7, 10, 0, tzinfo=dt_timezone.utc),
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('my_orders_status'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['orders'][0]['order_code'], 'ORD-LIVE001')
        self.assertEqual(response.json()['orders'][0]['status_label'], 'Accepted')
        self.assertEqual(response.json()['orders'][0]['placed_at_display'], '07 Apr 2026, 03:30 PM')
        self.assertEqual(response.json()['orders'][0]['payment_method'], 'Cash on Delivery')

    def test_homepage_booking_rejects_phone_number_longer_than_10_digits(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('index'), {
            'form_source': 'home_booking',
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '98765432101',
            'guests': 4,
            'date': '2026-03-25',
            'time': '19:30',
            'special_requests': 'Window seat if available',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Phone number cannot be more than 10 digits.')
        self.assertFalse(Booking.objects.filter(email='rahul@example.com').exists())

    def test_booking_page_requires_login_for_submission(self):
        response = self.client.post(reverse('booking'), {
            'name': 'Rahul Sharma',
            'email': 'rahul@example.com',
            'phone': '9876543210',
            'guests': 4,
            'date': '2026-03-25',
            'time': '19:30',
            'special_requests': 'Window seat if available',
        }, follow=True)

        login_url = reverse('login') + '?' + urlencode({'next': reverse('booking')})
        self.assertRedirects(response, login_url)
        self.assertContains(response, 'Please login first to book a table.')
        self.assertFalse(Booking.objects.filter(email='rahul@example.com').exists())


class PlacedOrderAdminTests(TestCase):
    def setUp(self):
        self.menu_item = MenuItem.objects.create(
            name='Paneer Butter Masala',
            description='Rich paneer curry.',
            price=320,
            category='main',
        )
        self.user = User.objects.create_user(
            username='customer1',
            email='customer@example.com',
            password='StrongPass123!',
        )
        self.admin_user = User.objects.create_superuser(
            username='siteadmin',
            email='siteadmin@example.com',
            password='StrongPass123!',
        )
        self.placed_at = timezone.now()
        self.order = Order.objects.create(
            item=self.menu_item,
            user=self.user,
            quantity=1,
            total_price=320,
            order_total=360,
            session_key='session-1',
            status=Order.STATUS_PLACED,
            approval_status=Order.APPROVAL_PENDING,
            order_code='ORD-ADMIN001',
            delivery_name='Customer One',
            delivery_email='customer@example.com',
            delivery_phone='9876543210',
            delivery_address='Block A, Connaught Place, New Delhi',
            delivery_status='Awaiting admin approval.',
            placed_at=self.placed_at,
        )
        self.delivery_partner = DeliveryPartner.objects.create(
            name='Rohit Kumar',
            phone='9876512001',
            vehicle=DeliveryPartner.VEHICLE_BIKE,
            default_status='Rider is on the way.',
            default_delivery_minutes=25,
            is_active=True,
        )
        self.admin_instance = PlacedOrderAdmin(PlacedOrder, AdminSite())

    def test_approval_status_is_editable_in_admin_order_form(self):
        self.assertNotIn('approval_status', self.admin_instance.readonly_fields)

    def test_accepting_order_requires_selected_delivery_partner(self):
        with self.assertRaisesMessage(ValueError, 'A delivery partner must be selected before accepting the order.'):
            self.admin_instance._update_grouped_order_status(self.order, Order.APPROVAL_ACCEPTED, completed=False)

    @mock.patch('hii.admin.timezone.now')
    def test_accepting_order_assigns_delivery_details(self, mocked_now):
        accepted_at = datetime(2026, 4, 28, 15, 0, tzinfo=dt_timezone.utc)
        mocked_now.return_value = accepted_at
        self.admin_instance._update_grouped_order_status(
            self.order,
            Order.APPROVAL_ACCEPTED,
            completed=False,
            delivery_partner=self.delivery_partner,
        )

        self.order.refresh_from_db()
        self.assertEqual(self.order.approval_status, Order.APPROVAL_ACCEPTED)
        self.assertEqual(self.order.delivery_partner, self.delivery_partner)
        self.assertEqual(self.order.delivery_agent_name, 'Rohit Kumar')
        self.assertEqual(self.order.delivery_agent_phone, '9876512001')
        self.assertEqual(self.order.delivery_agent_vehicle, DeliveryPartner.VEHICLE_BIKE)
        self.assertGreater(self.order.estimated_delivery_minutes, 0)
        self.assertIsNotNone(self.order.estimated_delivery_time)
        self.assertEqual(
            self.order.estimated_delivery_time,
            accepted_at + timedelta(minutes=self.delivery_partner.default_delivery_minutes),
        )
        self.assertIn('Order accepted by admin.', self.order.delivery_status)
        self.assertFalse(self.order.completed)

    def test_rejecting_order_clears_delivery_details(self):
        self.admin_instance._update_grouped_order_status(self.order, Order.APPROVAL_REJECTED)

        self.order.refresh_from_db()
        self.assertEqual(self.order.approval_status, Order.APPROVAL_REJECTED)
        self.assertIsNone(self.order.delivery_partner)
        self.assertEqual(self.order.delivery_agent_name, '')
        self.assertEqual(self.order.delivery_agent_phone, '')
        self.assertEqual(self.order.delivery_agent_vehicle, '')
        self.assertEqual(self.order.estimated_delivery_minutes, 0)
        self.assertIsNone(self.order.estimated_delivery_time)
        self.assertEqual(self.order.delivery_status, 'Order rejected by admin.')
        self.assertFalse(self.order.completed)

    def test_accepting_order_and_marking_completed_sets_delivered_status(self):
        self.admin_instance._update_grouped_order_status(
            self.order,
            Order.APPROVAL_ACCEPTED,
            completed=True,
            delivery_partner=self.delivery_partner,
        )

        self.order.refresh_from_db()
        self.assertEqual(self.order.approval_status, Order.APPROVAL_ACCEPTED)
        self.assertTrue(self.order.completed)
        self.assertEqual(self.order.delivery_status, 'Order delivered successfully.')
