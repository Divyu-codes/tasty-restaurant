import json
from uuid import uuid4
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode as form_urlencode
from urllib.request import Request, urlopen
from datetime import time, timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.conf import settings
from django.utils import timezone

from .forms import BookingForm
from .forms import ContactForm, OrderForm, SignupForm
from .models import Booking, Contact, MenuItem, OfferUsage, Order

HOME_ITEM_DISCOUNTS = [10, 15, 18, 20, 22, 25, 12, 17]
BOGO_PIZZA_NAMES = {
    'Margherita Pizza',
    'Farmhouse Pizza',
    'Cheese Burst Pizza',
    'Veggie Supreme Pizza',
}
HAPPY_HOURS_SESSION_KEY = 'happy_hours_discount_active'
HAPPY_HOURS_DISCOUNT_PERCENT = 30
FREE_DELIVERY_SESSION_KEY = 'free_delivery_active'
DELIVERY_FEE = 40
FREE_DELIVERY_THRESHOLD = 299
LIMITED_OFFER_MAX_USES = 2
LIMITED_OFFER_COOLDOWN_HOURS = 6
HAPPY_HOURS_START = time(17, 0)
HAPPY_HOURS_END = time(19, 0)
OFFER_SESSION_KEYS = {
    OfferUsage.OFFER_HAPPY_HOURS: HAPPY_HOURS_SESSION_KEY,
    OfferUsage.OFFER_FREE_DELIVERY: FREE_DELIVERY_SESSION_KEY,
}
OFFER_SUCCESS_MESSAGES = {
    OfferUsage.OFFER_HAPPY_HOURS: 'Happy Hours activated! Flat 30% OFF will apply in your cart.',
    OfferUsage.OFFER_FREE_DELIVERY: 'Free Delivery activated! Orders above Rs 299 will get delivery fee waived.',
}
ITEM_FALLBACK_IMAGES = {
    'Veg Spring Rolls': 'images/img1.jpeg',
    'Crispy Corn': 'images/imgc7.jpeg',
    'Paneer Tikka': 'images/img2.jpeg',
    'Hara Bhara Kabab': 'images/imgc8.jpeg',
    'French Fries': 'images/img3.jpeg',
    'Cheese Garlic Bread': 'images/imgc6.jpeg',
    'Veg Burger': 'images/imgc9.jpeg',
    'Cheese Burger': 'images/imgc10.jpeg',
    'Paneer Butter Masala': 'images/img4.jpeg',
    'Veg Biryani': 'images/img5.jpeg',
    'Margherita Pizza': 'images/img6.jpeg',
    'Farmhouse Pizza': 'images/imgf.jpeg',
    'Cheese Burst Pizza': 'images/imgc.jpeg',
    'Veggie Supreme Pizza': 'images/imgs.jpeg',
    'Butter Chicken': 'images/imgb.jpg',
    'Chicken Biryani': 'images/imgbb.jpeg',
    'Chicken Tandoori': 'images/imgt.jpeg',
    'Chocolate Cake': 'images/img7.jpeg',
    'Black Forest Cake': 'images/imgc1.jpeg',
    'Red Velvet Cake': 'images/imgc2.jpeg',
    'Butterscotch Cake': 'images/imgc3.jpeg',
    'Chocolate Pastry': 'images/imgc4.jpeg',
    'Pineapple Pastry': 'images/imgc5.jpeg',
    'Ice Cream Sundae': 'images/img8.jpeg',
    'Gulab Jamun': 'images/img9.jpeg',
    'Cold Coffee': 'images/img10.jpeg',
    'Fresh Lime Soda': 'images/img11.jpeg',
    'Mango Shake': 'images/img12.jpeg',
    'Tomato Soup': 'images/img17.jpeg',
    'Sweet Corn Soup': 'images/img18.jpeg',
    'Hot and Sour Soup': 'images/img19.jpeg',
    'Dal Chawal': 'images/img20.jpeg',
    'Kadhi Chawal': 'images/img21.jpeg',
    'Aloo Naan': 'images/img22.jpeg',
}
CATEGORY_FALLBACK_IMAGES = {
    'appetizer': 'images/img1.jpeg',
    'main': 'images/img4.jpeg',
    'nonveg': 'images/img13.jpeg',
    'dessert': 'images/img7.jpeg',
    'drink': 'images/img10.jpeg',
    'soup': 'images/img11.jpeg',
    'desi': 'images/img5.jpeg',
}


def get_menu_offer_lookup():
    offer_lookup = {}
    for index, menu_item in enumerate(MenuItem.objects.order_by('id').only('id', 'price')):
        discount_percent = HOME_ITEM_DISCOUNTS[index % len(HOME_ITEM_DISCOUNTS)]
        offer_lookup[menu_item.id] = {
            'discount_percent': discount_percent,
            'offer_price': round(menu_item.price * (100 - discount_percent) / 100),
        }
    return offer_lookup


def apply_menu_offer_pricing(item, offer_lookup=None, index=None):
    if offer_lookup is not None:
        offer_details = offer_lookup.get(item.id)
        if offer_details:
            item.discount_percent = offer_details['discount_percent']
            item.offer_price = offer_details['offer_price']
            return item
    if index is None:
        index = 0
    item.discount_percent = HOME_ITEM_DISCOUNTS[index % len(HOME_ITEM_DISCOUNTS)]
    item.offer_price = round(item.price * (100 - item.discount_percent) / 100)
    return item


def format_order_datetime(value):
    if not value:
        return '-'
    return timezone.localtime(value).strftime('%d %b %Y, %I:%M %p')


def is_happy_hours_live():
    current_local_time = timezone.localtime().time()
    return HAPPY_HOURS_START <= current_local_time < HAPPY_HOURS_END


def login_redirect_url(next_url):
    return f"{reverse('login')}?{urlencode({'next': next_url})}"


def logout_view(request):
    logout(request)
    return redirect('login')


def clear_frontend_admin_session(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        logout(request)


def order_access_denied_for_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def redirect_admin_order_access(request):
    messages.error(request, 'Admin user cannot access order features.')
    return redirect('index')


def get_delivery_assignment(delivery_partner):
    return {
        'delivery_agent_name': delivery_partner.name,
        'delivery_agent_phone': delivery_partner.phone,
        'delivery_agent_vehicle': delivery_partner.vehicle,
        'estimated_delivery_minutes': delivery_partner.default_delivery_minutes,
        'delivery_status': delivery_partner.default_status,
    }


def get_pending_approval_details():
    return {
        'delivery_agent_name': 'Will be assigned after admin approval',
        'delivery_agent_phone': 'Available after approval',
        'delivery_agent_vehicle': 'Available after approval',
        'estimated_delivery_minutes': 0,
        'estimated_delivery_time': None,
        'delivery_status': 'Your order is waiting for admin approval.',
    }


def build_order_status_details(order):
    if order.approval_status == Order.APPROVAL_REJECTED:
        return {
            'status_label': 'Rejected by Admin',
            'status_class': 'rejected',
        }
    if order.completed:
        return {
            'status_label': 'Delivered',
            'status_class': 'delivered',
        }
    if order.approval_status == Order.APPROVAL_ACCEPTED:
        return {
            'status_label': 'Accepted',
            'status_class': 'accepted',
        }
    return {
        'status_label': 'Pending Approval',
        'status_class': 'pending',
    }


def get_estimated_delivery_display(order):
    if order.approval_status == Order.APPROVAL_REJECTED:
        return 'Order was rejected by admin'
    if order.estimated_delivery_time:
        return format_order_datetime(order.estimated_delivery_time)
    if order.approval_status == Order.APPROVAL_PENDING:
        return 'Will appear after approval'
    return 'Delivery update will appear soon'


def get_user_orders_payload(user):
    orders = []
    grouped_orders = (
        Order.objects.filter(user=user, status=Order.STATUS_PLACED)
        .select_related('item')
        .order_by('-placed_at', '-id')
    )
    orders_by_code = {}
    for entry in grouped_orders:
        order_group = orders_by_code.setdefault(entry.order_code, {
            'order_code': entry.order_code,
            'placed_at': entry.placed_at,
            'placed_at_display': format_order_datetime(entry.placed_at),
            'order_total': entry.order_total,
            'delivery_name': entry.delivery_name,
            'delivery_phone': entry.delivery_phone,
            'delivery_address': entry.delivery_address,
            'payment_method': entry.get_payment_method_display(),
            'payment_upi_id': entry.payment_upi_id,
            'delivery_status': entry.delivery_status,
            'estimated_delivery_time': entry.estimated_delivery_time,
            'estimated_delivery_display': get_estimated_delivery_display(entry),
            'approval_status': entry.approval_status,
            'completed': entry.completed,
            'items': [],
        })
        order_group['items'].append(f'{entry.item.name} x {entry.quantity}')

    for order_group in orders_by_code.values():
        order_group['items_summary'] = ', '.join(order_group['items'])
        order_group.update(build_order_status_details(type('OrderSnapshot', (), order_group)()))
        order_group.pop('items', None)
        order_group.pop('placed_at', None)
        order_group.pop('estimated_delivery_time', None)
        orders.append(order_group)
    return orders


def get_limited_offer_status(request, offer_code):
    offer_names = {
        OfferUsage.OFFER_HAPPY_HOURS: 'Happy Hours',
        OfferUsage.OFFER_FREE_DELIVERY: 'Free Delivery',
    }
    if offer_code == OfferUsage.OFFER_HAPPY_HOURS and not is_happy_hours_live():
        return {
            'available': False,
            'requires_login': not request.user.is_authenticated,
            'remaining_uses': 0,
            'cooldown_until': None,
            'message': 'This offer can only be activated between 5:00 PM and 7:00 PM.',
            'offer_name': offer_names[offer_code],
        }
    default_status = {
        'available': request.user.is_authenticated,
        'requires_login': not request.user.is_authenticated,
        'remaining_uses': LIMITED_OFFER_MAX_USES if request.user.is_authenticated else 0,
        'cooldown_until': None,
        'message': 'Login to unlock this offer.' if not request.user.is_authenticated else '',
        'offer_name': offer_names[offer_code],
    }
    if not request.user.is_authenticated:
        return default_status

    usage, _ = OfferUsage.objects.get_or_create(
        user=request.user,
        offer_code=offer_code,
    )
    now = timezone.now()
    if usage.cooldown_until and usage.cooldown_until <= now:
        usage.activation_count = 0
        usage.cooldown_until = None
        usage.save(update_fields=['activation_count', 'cooldown_until'])

    if usage.cooldown_until and usage.cooldown_until > now:
        return {
            'available': False,
            'requires_login': False,
            'remaining_uses': 0,
            'cooldown_until': usage.cooldown_until,
            'message': f"Available again after {usage.cooldown_until.strftime('%I:%M %p')}.",
            'offer_name': offer_names[offer_code],
        }

    remaining_uses = max(0, LIMITED_OFFER_MAX_USES - usage.activation_count)
    return {
        'available': remaining_uses > 0,
        'requires_login': False,
        'remaining_uses': remaining_uses,
        'cooldown_until': None,
        'message': f'{remaining_uses} of {LIMITED_OFFER_MAX_USES} uses left.' if remaining_uses else '',
        'offer_name': offer_names[offer_code],
    }


def get_cart_pricing_context(request, session_key):
    cart_items_qs = Order.objects.filter(
        session_key=session_key,
        status=Order.STATUS_CART,
    ).select_related('item')
    cart_items = list(cart_items_qs)
    offer_lookup = get_menu_offer_lookup()
    happy_hours_active = request.session.get(HAPPY_HOURS_SESSION_KEY, False) and is_happy_hours_live()
    free_delivery_active = request.session.get(FREE_DELIVERY_SESSION_KEY, False)

    for cart_item in cart_items:
        apply_menu_offer_pricing(cart_item.item, offer_lookup=offer_lookup)
        enrich_cart_item(cart_item)
        if happy_hours_active:
            cart_item.discount_amount = round(cart_item.line_total * HAPPY_HOURS_DISCOUNT_PERCENT / 100, 2)
            cart_item.final_line_total = round(cart_item.line_total - cart_item.discount_amount, 2)
        cart_item.fallback_image = ITEM_FALLBACK_IMAGES.get(
            cart_item.item.name,
            CATEGORY_FALLBACK_IMAGES.get(cart_item.item.category, 'images/img1.jpeg')
        )
        cart_item.display_image_url = cart_item.item.image.url if cart_item.item.image else cart_item.fallback_image
        cart_item.display_image_is_static = not bool(cart_item.item.image)
        cart_item.use_placeholder_art = not bool(cart_item.display_image_url)

    subtotal = round(sum(item.final_line_total for item in cart_items), 2)
    cart_discount_total = round(sum(item.discount_amount for item in cart_items), 2)
    delivery_fee = DELIVERY_FEE if cart_items else 0
    free_delivery_unlocked = free_delivery_active and subtotal >= FREE_DELIVERY_THRESHOLD
    final_delivery_fee = 0 if free_delivery_unlocked else delivery_fee
    total = round(subtotal + final_delivery_fee, 2)

    return {
        'cart_items_qs': cart_items_qs,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'cart_discount_total': cart_discount_total,
        'delivery_fee': delivery_fee,
        'final_delivery_fee': final_delivery_fee,
        'total': total,
        'happy_hours_active': happy_hours_active,
        'free_delivery_active': free_delivery_active,
        'free_delivery_unlocked': free_delivery_unlocked,
    }


def phonepe_is_configured():
    return bool(
        settings.PHONEPE_CLIENT_ID and
        settings.PHONEPE_CLIENT_SECRET and
        settings.PHONEPE_CLIENT_VERSION
    )


def phonepe_request(url, *, method='GET', data=None, headers=None):
    request = Request(url, method=method, headers=headers or {})
    if data is not None:
        request.data = data
    with urlopen(request, timeout=30) as response:
        raw = response.read().decode('utf-8')
        return json.loads(raw) if raw else {}


def phonepe_fetch_access_token():
    payload = form_urlencode({
        'client_id': settings.PHONEPE_CLIENT_ID,
        'client_version': settings.PHONEPE_CLIENT_VERSION,
        'client_secret': settings.PHONEPE_CLIENT_SECRET,
        'grant_type': 'client_credentials',
    }).encode('utf-8')
    response = phonepe_request(
        settings.PHONEPE_AUTH_URL,
        method='POST',
        data=payload,
        headers={
            'Content-Type': 'application/x-www-form-urlencoded',
        },
    )
    return (
        response.get('access_token') or
        response.get('accessToken') or
        response.get('data', {}).get('accessToken') or
        response.get('data', {}).get('access_token')
    )


def extract_phonepe_payment_url(response):
    candidates = [
        response.get('redirectUrl'),
        response.get('paymentUrl'),
        response.get('data', {}).get('redirectUrl'),
        response.get('data', {}).get('paymentUrl'),
        response.get('data', {}).get('instrumentResponse', {}).get('redirectInfo', {}).get('url'),
    ]
    for candidate in candidates:
        if candidate:
            return candidate
    return None


def create_phonepe_payment_url(request, merchant_order_id, amount_rupees):
    access_token = phonepe_fetch_access_token()
    if not access_token:
        raise ValueError('PhonePe auth token could not be generated.')

    payload = {
        'merchantOrderId': merchant_order_id,
        'amount': int(round(amount_rupees * 100)),
        'expireAfter': 1200,
        'metaInfo': {
            'udf1': 'tasty-restaurant',
            'udf2': request.user.username if request.user.is_authenticated else 'guest',
        },
        'paymentFlow': {
            'type': 'PG_CHECKOUT',
            'message': f'Pay for order {merchant_order_id}',
            'merchantUrls': {
                'redirectUrl': request.build_absolute_uri(reverse('phonepe_return')),
            },
        },
    }
    response = phonepe_request(
        settings.PHONEPE_PAY_URL,
        method='POST',
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'O-Bearer {access_token}',
        },
    )
    payment_url = extract_phonepe_payment_url(response)
    if not payment_url:
        raise ValueError('PhonePe payment URL was not returned.')
    return payment_url


def fetch_phonepe_order_status(merchant_order_id):
    access_token = phonepe_fetch_access_token()
    if not access_token:
        raise ValueError('PhonePe auth token could not be generated.')
    url = settings.PHONEPE_ORDER_STATUS_URL_TEMPLATE.format(merchant_order_id=merchant_order_id)
    return phonepe_request(
        url,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'O-Bearer {access_token}',
        },
    )


def is_phonepe_payment_successful(status_response):
    status_values = [
        status_response.get('state'),
        status_response.get('status'),
        status_response.get('code'),
        status_response.get('data', {}).get('state'),
        status_response.get('data', {}).get('status'),
        status_response.get('data', {}).get('paymentState'),
        status_response.get('data', {}).get('paymentStatus'),
    ]
    normalized_values = {str(value).upper() for value in status_values if value}
    return bool(normalized_values & {
        'COMPLETED',
        'SUCCESS',
        'PAYMENT_SUCCESS',
        'PAYMENT_SUCCESSFUL',
        'PAID',
    })


def finalize_order_from_checkout_data(request, checkout_data, pricing_context):
    placed_at = timezone.now()
    pending_approval_details = get_pending_approval_details()

    for cart_item in pricing_context['cart_items']:
        Order.objects.filter(pk=cart_item.pk).update(
            user=request.user if request.user.is_authenticated else cart_item.user,
            total_price=cart_item.final_line_total,
            order_total=pricing_context['total'],
            status=Order.STATUS_PLACED,
            approval_status=Order.APPROVAL_PENDING,
            order_code=checkout_data['order_code'],
            delivery_name=checkout_data['name'],
            delivery_email=checkout_data['email'],
            delivery_phone=checkout_data['phone'],
            delivery_address=checkout_data['delivery_address'],
            payment_method=checkout_data['payment_method'],
            payment_upi_id=checkout_data.get('upi_id', ''),
            delivery_agent_name='',
            delivery_agent_phone='',
            delivery_agent_vehicle='',
            estimated_delivery_minutes=0,
            estimated_delivery_time=None,
            delivery_status='Awaiting admin approval.',
            completed=False,
            placed_at=placed_at,
        )

    request.session.pop(HAPPY_HOURS_SESSION_KEY, None)
    request.session.pop(FREE_DELIVERY_SESSION_KEY, None)
    request.session.pop('phonepe_pending_checkout', None)

    return {
        'total': pricing_context['total'],
        'order_code': checkout_data['order_code'],
        'approval_status': Order.APPROVAL_PENDING,
        'delivery_name': checkout_data['name'],
        'delivery_phone': checkout_data['phone'],
        'delivery_address': checkout_data['delivery_address'],
        'payment_method': dict(Order.PAYMENT_CHOICES).get(checkout_data['payment_method'], checkout_data['payment_method']),
        'placed_at': placed_at,
        **pending_approval_details,
    }


def activate_limited_offer(request, offer_code, redirect_to):
    if not request.user.is_authenticated:
        messages.warning(request, 'Please login first to use this offer.')
        return redirect(login_redirect_url(request.path))

    offer_status = get_limited_offer_status(request, offer_code)
    if not offer_status['available']:
        messages.error(
            request,
            f"{offer_status['offer_name']} is temporarily unavailable for your account. {offer_status['message']}".strip()
        )
        return redirect(redirect_to)

    usage, _ = OfferUsage.objects.get_or_create(
        user=request.user,
        offer_code=offer_code,
    )
    now = timezone.now()
    usage.activation_count += 1
    usage.last_activated_at = now
    if usage.activation_count >= LIMITED_OFFER_MAX_USES:
        usage.cooldown_until = now + timedelta(hours=LIMITED_OFFER_COOLDOWN_HOURS)
    else:
        usage.cooldown_until = None
    usage.save()

    request.session[OFFER_SESSION_KEYS[offer_code]] = True
    remaining_uses = max(0, LIMITED_OFFER_MAX_USES - usage.activation_count)
    success_message = OFFER_SUCCESS_MESSAGES[offer_code]
    if remaining_uses:
        success_message = f'{success_message} You can use this offer {remaining_uses} more time.'
    else:
        success_message = (
            f'{success_message} You have reached the {LIMITED_OFFER_MAX_USES}-use limit. '
            f'It will be available again after {usage.cooldown_until.strftime("%I:%M %p")}.'
        )
    messages.success(request, success_message)
    return redirect(redirect_to)


def is_bogo_pizza(menu_item):
    return menu_item.name in BOGO_PIZZA_NAMES


def enrich_cart_item(cart_item):
    cart_item.is_bogo_offer = is_bogo_pizza(cart_item.item)
    cart_item.free_quantity = cart_item.quantity // 2 if cart_item.is_bogo_offer else 0
    cart_item.payable_quantity = cart_item.quantity - cart_item.free_quantity
    unit_price = getattr(cart_item.item, 'offer_price', cart_item.item.price)
    cart_item.line_total = cart_item.payable_quantity * unit_price
    cart_item.original_line_total = cart_item.quantity * cart_item.item.price
    cart_item.discount_amount = 0
    cart_item.final_line_total = cart_item.line_total
    return cart_item


def index(request):
    clear_frontend_admin_session(request)
    items = list(MenuItem.objects.all())
    for index, item in enumerate(items):
        apply_menu_offer_pricing(item, index=index)

    if request.method == 'POST' and request.POST.get('form_source') == 'home_booking':
        if not request.user.is_authenticated:
            messages.warning(request, 'Please login first to book a table.')
            return redirect(login_redirect_url(f"{reverse('index')}#table-booking"))
        booking_form = BookingForm(request.POST)
        if booking_form.is_valid():
            booking_form.save()
            messages.success(request, 'Your table has been booked successfully!')
            return redirect(f"{reverse('index')}#table-booking")
    else:
        booking_form = BookingForm()

    return render(request, 'index.html', {
        'items': items,
        'booking_form': booking_form,
        'happy_hours_offer': get_limited_offer_status(request, OfferUsage.OFFER_HAPPY_HOURS),
        'free_delivery_offer': get_limited_offer_status(request, OfferUsage.OFFER_FREE_DELIVERY),
    })


def menu(request):
    clear_frontend_admin_session(request)
    items = list(MenuItem.objects.all())
    for index, item in enumerate(items):
        apply_menu_offer_pricing(item, index=index)
    return render(request, 'menu.html', {'items': items})


def activate_happy_hours(request):
    clear_frontend_admin_session(request)
    return activate_limited_offer(
        request,
        OfferUsage.OFFER_HAPPY_HOURS,
        f"{reverse('menu')}#menu",
    )


def activate_free_delivery(request):
    clear_frontend_admin_session(request)
    return activate_limited_offer(
        request,
        OfferUsage.OFFER_FREE_DELIVERY,
        'cart',
    )


def add_to_cart(request, id):
    clear_frontend_admin_session(request)
    if not request.user.is_authenticated:
        messages.warning(request, 'Please login first to add items to your cart.')
        return redirect(login_redirect_url(request.path))
    if order_access_denied_for_user(request.user):
        return redirect_admin_order_access(request)

    menu = get_object_or_404(MenuItem, id=id)

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key

    order_item, created = Order.objects.get_or_create(
        item=menu,
        session_key=session_key,
        status=Order.STATUS_CART,
        defaults={
            'user': request.user if request.user.is_authenticated else None,
        }
    )

    quantity_step = 2 if is_bogo_pizza(menu) else 1

    if created:
        order_item.quantity = quantity_step
        order_item.save()
    else:
        if request.user.is_authenticated and order_item.user_id is None:
            order_item.user = request.user
        order_item.quantity += quantity_step
        order_item.save()

    return redirect('cart')


def update_cart_quantity(request, id, action):
    clear_frontend_admin_session(request)
    if request.method != 'POST':
        return redirect('cart')
    if order_access_denied_for_user(request.user):
        return redirect_admin_order_access(request)

    if not request.session.session_key:
        request.session.create()

    session_key = request.session.session_key
    order_item = get_object_or_404(
        Order,
        item_id=id,
        session_key=session_key,
        status=Order.STATUS_CART,
    )
    quantity_step = 2 if is_bogo_pizza(order_item.item) else 1

    if action == 'increase':
        order_item.quantity += quantity_step
        order_item.save()
    elif action == 'decrease':
        if order_item.quantity > quantity_step:
            order_item.quantity -= quantity_step
            order_item.save()
        else:
            order_item.delete()

    return redirect('cart')


def cart(request):
    clear_frontend_admin_session(request)
    if order_access_denied_for_user(request.user):
        return redirect_admin_order_access(request)

    if not request.session.session_key:
        request.session.create()

    session_key = request.session.session_key

    pricing_context = get_cart_pricing_context(request, session_key)
    cart_items_qs = pricing_context['cart_items_qs']
    cart_items = pricing_context['cart_items']
    subtotal = pricing_context['subtotal']
    cart_discount_total = pricing_context['cart_discount_total']
    delivery_fee = pricing_context['delivery_fee']
    final_delivery_fee = pricing_context['final_delivery_fee']
    total = pricing_context['total']
    happy_hours_active = pricing_context['happy_hours_active']
    free_delivery_active = pricing_context['free_delivery_active']
    free_delivery_unlocked = pricing_context['free_delivery_unlocked']

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid() and cart_items_qs.exists():
            order_code = f"ORD-{uuid4().hex[:10].upper()}"
            full_delivery_address = form.get_full_delivery_address()
            checkout_data = {
                'order_code': order_code,
                'name': form.cleaned_data['name'],
                'email': form.cleaned_data['email'],
                'phone': form.cleaned_data['phone'],
                'delivery_address': full_delivery_address,
                'payment_method': form.cleaned_data['payment_method'],
                'upi_id': '',
            }
            if checkout_data['payment_method'] == Order.PAYMENT_UPI:
                request.session['phonepe_pending_checkout'] = checkout_data
                try:
                    payment_url = create_phonepe_payment_url(request, order_code, total)
                except (HTTPError, URLError, ValueError, json.JSONDecodeError) as error:
                    request.session.pop('phonepe_pending_checkout', None)
                    messages.error(request, f'PhonePe payment could not be started. {error}')
                else:
                    return redirect(payment_url)
            success_context = finalize_order_from_checkout_data(request, checkout_data, pricing_context)
            return render(request, 'order_success.html', success_context)
    else:
        form = OrderForm()

    return render(request, 'cart.html', {
        'cart': cart_items,
        'total': total,
        'subtotal': subtotal,
        'order_form': form,
        'happy_hours_active': happy_hours_active,
        'cart_discount_total': cart_discount_total,
        'free_delivery_active': free_delivery_active,
        'delivery_fee': delivery_fee,
        'final_delivery_fee': final_delivery_fee,
        'free_delivery_threshold': FREE_DELIVERY_THRESHOLD,
        'free_delivery_unlocked': free_delivery_unlocked,
    })


@login_required(login_url='login')
def cart_view(request):
    clear_frontend_admin_session(request)
    return cart(request)


def booking(request):
    clear_frontend_admin_session(request)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.warning(request, 'Please login first to book a table.')
            return redirect(login_redirect_url(reverse('booking')))
        form = BookingForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your table has been booked successfully!')
            return redirect('booking')
    else:
        form = BookingForm()

    return render(request, 'booking.html', {'form': form})


def contact(request):
    clear_frontend_admin_session(request)
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            Contact.objects.create(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                message=form.cleaned_data['message']
            )

            messages.success(request, "Message sent successfully!")
            return redirect('contact')
    else:
        form = ContactForm()

    return render(request, 'contact.html', {'form': form})


def remove_from_cart(request, id):
    clear_frontend_admin_session(request)
    if order_access_denied_for_user(request.user):
        return redirect_admin_order_access(request)

    if not request.session.session_key:
        request.session.create()

    session_key = request.session.session_key

    Order.objects.filter(
        item_id=id,
        session_key=session_key,
        status=Order.STATUS_CART,
    ).delete()

    return redirect('cart')


def about(request):
    clear_frontend_admin_session(request)
    return render(request, 'about.html')


@login_required(login_url='login')
def booking_list(request):
    clear_frontend_admin_session(request)
    bookings = Booking.objects.all()
    return render(request, 'booking_list.html', {'bookings': bookings})


@login_required(login_url='login')
def my_orders(request):
    clear_frontend_admin_session(request)
    return render(request, 'my_orders.html', {'orders': get_user_orders_payload(request.user)})


@login_required(login_url='login')
def my_orders_status(request):
    clear_frontend_admin_session(request)
    return JsonResponse({'orders': get_user_orders_payload(request.user)})


@login_required(login_url='login')
def phonepe_return(request):
    clear_frontend_admin_session(request)
    pending_checkout = request.session.get('phonepe_pending_checkout')
    if not pending_checkout:
        messages.error(request, 'No pending PhonePe payment was found for this session.')
        return redirect('cart')

    session_key = request.session.session_key
    if not session_key:
        messages.error(request, 'Your cart session has expired. Please try again.')
        request.session.pop('phonepe_pending_checkout', None)
        return redirect('cart')

    pricing_context = get_cart_pricing_context(request, session_key)
    if not pricing_context['cart_items']:
        messages.error(request, 'Your cart is empty, so the payment could not be finalized.')
        request.session.pop('phonepe_pending_checkout', None)
        return redirect('cart')

    try:
        status_response = fetch_phonepe_order_status(pending_checkout['order_code'])
    except (HTTPError, URLError, ValueError, json.JSONDecodeError) as error:
        messages.error(request, f'PhonePe payment status could not be verified. {error}')
        return redirect('cart')

    if not is_phonepe_payment_successful(status_response):
        messages.error(request, 'UPI payment was not completed. Please try again.')
        request.session.pop('phonepe_pending_checkout', None)
        return redirect('cart')

    success_context = finalize_order_from_checkout_data(request, pending_checkout, pricing_context)
    messages.success(request, 'PhonePe UPI test payment completed successfully.')
    return render(request, 'order_success.html', success_context)


def signup(request):
    clear_frontend_admin_session(request)
    if request.user.is_authenticated:
        return redirect('index')

    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            authenticated_user = authenticate(
                request,
                username=user.username,
                password=form.cleaned_data['password1'],
            )
            if authenticated_user is not None:
                login(request, authenticated_user)
            messages.success(request, 'Account created successfully!')
            return redirect('index')
    else:
        form = SignupForm()

    return render(request, 'signup.html', {'form': form})
