import random

from django.contrib.auth.models import User
from django.db import models

# CATEGORY
CATEGORY_CHOICES = [
    ('appetizer', 'Appetizer'),
    ('main', 'Main Course'),
    ('nonveg', 'Non Veg'),
    ('dessert', 'Dessert'),
    ('drink', 'Drink'),
    ('soup', 'Soup'),
    ('desi', 'Desi'),
]


# MENU ITEM
class MenuItem(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.FloatField()
    image = models.ImageField(upload_to='menu/', blank=True, null=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    available = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class DeliveryPartner(models.Model):
    VEHICLE_BIKE = 'Bike'
    VEHICLE_SCOOTER = 'Scooter'
    VEHICLE_CAR = 'Car'
    VEHICLE_CHOICES = [
        (VEHICLE_BIKE, 'Bike'),
        (VEHICLE_SCOOTER, 'Scooter'),
        (VEHICLE_CAR, 'Car'),
    ]

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    vehicle = models.CharField(max_length=30, choices=VEHICLE_CHOICES, default=VEHICLE_BIKE)
    default_status = models.CharField(max_length=100, default='Delivery partner has been assigned.')
    default_delivery_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.name} ({self.phone})'

    class Meta:
        ordering = ('name',)
        verbose_name = 'Delivery Partner'
        verbose_name_plural = 'Delivery Partners'


# ORDER (CART + PLACED ORDER ITEMS)
class Order(models.Model):
    STATUS_CART = 'cart'
    STATUS_PLACED = 'placed'
    STATUS_CHOICES = [
        (STATUS_CART, 'Cart'),
        (STATUS_PLACED, 'Placed'),
    ]
    APPROVAL_PENDING = 'pending'
    APPROVAL_ACCEPTED = 'accepted'
    APPROVAL_REJECTED = 'rejected'
    APPROVAL_CHOICES = [
        (APPROVAL_PENDING, 'Pending'),
        (APPROVAL_ACCEPTED, 'Accepted'),
        (APPROVAL_REJECTED, 'Rejected'),
    ]
    PAYMENT_COD = 'cod'
    PAYMENT_UPI = 'upi'
    PAYMENT_CHOICES = [
        (PAYMENT_COD, 'Cash on Delivery'),
        (PAYMENT_UPI, 'PhonePe'),
    ]

    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.IntegerField(default=1)
    total_price = models.FloatField(default=0)
    order_total = models.FloatField(default=0)
    session_key = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_CART, db_index=True)
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_CHOICES,
        default=APPROVAL_PENDING,
        db_index=True,
    )
    order_code = models.CharField(max_length=32, blank=True, db_index=True)
    delivery_name = models.CharField(max_length=100, blank=True)
    delivery_email = models.EmailField(blank=True)
    delivery_phone = models.CharField(max_length=15, blank=True)
    delivery_address = models.TextField(blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_COD)
    payment_upi_id = models.CharField(max_length=120, blank=True)
    delivery_partner = models.ForeignKey(
        DeliveryPartner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    delivery_agent_name = models.CharField(max_length=100, blank=True)
    delivery_agent_phone = models.CharField(max_length=20, blank=True)
    delivery_agent_vehicle = models.CharField(max_length=50, blank=True)
    estimated_delivery_minutes = models.PositiveIntegerField(default=0)
    estimated_delivery_time = models.DateTimeField(null=True, blank=True)
    delivery_status = models.CharField(max_length=100, blank=True)
    completed = models.BooleanField(default=False)
    placed_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.status == self.STATUS_CART or not self.total_price:
            self.total_price = self.item.price * self.quantity
        super().save(*args, **kwargs)

    def customer_name(self):
        if self.user:
            full_name = f"{self.user.first_name} {self.user.last_name}".strip()
            return full_name or self.user.username
        return 'Guest'

    def order_customer(self):
        return self.delivery_name or self.customer_name()

    def is_approved(self):
        return self.approval_status == self.APPROVAL_ACCEPTED

    def __str__(self):
        if self.status == self.STATUS_PLACED:
            return f"{self.order_code or self.pk} - {self.item.name} x {self.quantity} ({self.get_approval_status_display()})"
        return f"{self.item.name} x {self.quantity} - {self.customer_name()}"

    class Meta:
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'


class PlacedOrder(Order):
    class Meta:
        proxy = True
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'


class OfferUsage(models.Model):
    OFFER_HAPPY_HOURS = 'happy_hours'
    OFFER_FREE_DELIVERY = 'free_delivery'
    OFFER_CHOICES = [
        (OFFER_HAPPY_HOURS, 'Happy Hours'),
        (OFFER_FREE_DELIVERY, 'Free Delivery'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='offer_usages')
    offer_code = models.CharField(max_length=30, choices=OFFER_CHOICES)
    activation_count = models.PositiveIntegerField(default=0)
    last_activated_at = models.DateTimeField(null=True, blank=True)
    cooldown_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'offer_code')
        verbose_name = 'Offer Usage'
        verbose_name_plural = 'Offer Usage'

    def __str__(self):
        return f'{self.user.username} - {self.offer_code} ({self.activation_count})'


# BOOKING
class Booking(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    booking_id = models.CharField(max_length=6, unique=True, blank=True, editable=False)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    date = models.DateField()
    time = models.TimeField()
    guests = models.IntegerField()
    special_requests = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)

    def save(self, *args, **kwargs):
        if not self.booking_id:
            self.booking_id = self.generate_booking_id()
        super().save(*args, **kwargs)

    @classmethod
    def generate_booking_id(cls):
        while True:
            booking_id = f'TR{random.randint(1000, 9999)}'
            if not cls.objects.filter(booking_id=booking_id).exists():
                return booking_id

    def __str__(self):
        return f'{self.booking_id} - {self.name}'


# CONTACT
class Contact(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()

    def __str__(self):
        return self.name
