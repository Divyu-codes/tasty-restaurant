from django.contrib import admin
from django.contrib import messages
from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import logout
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Min
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from .models import Booking, Contact, DeliveryPartner, MenuItem, OfferUsage, Order, PlacedOrder


class DeliveryPartnerChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.name


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'available')
    list_filter = ('category', 'available')
    search_fields = ('name', 'description')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'email')
    search_fields = ('name', 'email', 'message')


@admin.register(OfferUsage)
class OfferUsageAdmin(admin.ModelAdmin):
    list_display = ('user', 'offer_code', 'activation_count', 'last_activated_at', 'cooldown_until')
    list_filter = ('offer_code',)
    search_fields = ('user__username', 'user__email')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('booking_id', 'name', 'phone', 'date', 'time', 'guests', 'status')
    list_editable = ('status',)
    list_filter = ('status', 'date')
    search_fields = ('booking_id', 'name', 'email', 'phone')
    readonly_fields = ('booking_id',)

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = Booking.objects.filter(pk=obj.pk).values_list('status', flat=True).first()

        super().save_model(request, obj, form, change)

        if previous_status == Booking.STATUS_PENDING and obj.status == Booking.STATUS_CONFIRMED:
            self.send_booking_confirmation(obj)

    def send_booking_confirmation(self, booking):
        subject = f'Your table booking is confirmed - {booking.booking_id}'
        message = (
            f'Dear {booking.name},\n\n'
            f'Your table booking has been confirmed.\n\n'
            f'Booking ID: {booking.booking_id}\n'
            f'Date: {booking.date:%d %b %Y}\n'
            f'Time: {booking.time:%I:%M %p}\n'
            f'Guests: {booking.guests}\n\n'
            'Thank you for choosing Tasty Restaurant.'
        )
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [booking.email],
            fail_silently=False,
        )


@admin.register(DeliveryPartner)
class DeliveryPartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'vehicle', 'default_delivery_minutes', 'is_active')
    list_filter = ('vehicle', 'is_active')
    search_fields = ('name', 'phone')


class PlacedOrderAdminForm(forms.ModelForm):
    class Meta:
        model = PlacedOrder
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['delivery_partner'] = DeliveryPartnerChoiceField(
            queryset=DeliveryPartner.objects.filter(is_active=True),
            required=False,
        )

    def clean(self):
        cleaned_data = super().clean()
        approval_status = cleaned_data.get('approval_status')
        delivery_partner = cleaned_data.get('delivery_partner')
        if approval_status == Order.APPROVAL_ACCEPTED and not delivery_partner:
            self.add_error('delivery_partner', 'Please select a delivery partner before accepting the order.')
        return cleaned_data


@admin.register(PlacedOrder)
class PlacedOrderAdmin(admin.ModelAdmin):
    form = PlacedOrderAdminForm
    actions = ('accept_selected_orders', 'reject_selected_orders')
    list_display = (
        'order_code',
        'order_customer',
        'payment_method',
        'approval_status',
        'completion_status_display',
        'delivery_agent_name',
        'delivery_status',
        'expected_delivery_display',
        'delivery_phone',
        'ordered_items',
        'order_total',
        'placed_at',
    )
    list_filter = ('approval_status', 'completed', 'placed_at')
    search_fields = (
        'order_code',
        'approval_status',
        'delivery_name',
        'delivery_email',
        'delivery_phone',
        'delivery_address',
        'payment_method',
        'delivery_agent_name',
        'delivery_agent_phone',
        'delivery_agent_vehicle',
        'delivery_status',
        'order_code',
        'item__name',
        'user__username',
        'user__email',
        'session_key',
    )
    readonly_fields = (
        'order_code',
        'delivery_name',
        'delivery_email',
        'delivery_phone',
        'delivery_address',
        'payment_method',
        'delivery_agent_name',
        'delivery_agent_phone',
        'delivery_agent_vehicle',
        'estimated_delivery_minutes',
        'estimated_delivery_time',
        'delivery_status',
        'expected_delivery_display',
        'user',
        'ordered_items',
        'order_total',
        'placed_at',
        'session_key',
        'completion_status_display',
    )
    fields = (
        'order_code',
        'order_total',
        'approval_status',
        'completion_status_display',
        'completed',
        'placed_at',
        'ordered_items',
        'user',
        'delivery_name',
        'delivery_email',
        'delivery_phone',
        'delivery_address',
        'payment_method',
        'delivery_partner',
        'delivery_agent_name',
        'delivery_agent_phone',
        'delivery_agent_vehicle',
        'delivery_status',
        'estimated_delivery_minutes',
        'estimated_delivery_time',
        'expected_delivery_display',
        'session_key',
    )
    ordering = ('-placed_at', '-id')

    def get_queryset(self, request):
        grouped_order_ids = (
            Order.objects.filter(status=Order.STATUS_PLACED)
            .values('order_code')
            .annotate(first_id=Min('id'))
            .values_list('first_id', flat=True)
        )
        return (
            super()
            .get_queryset(request)
            .filter(pk__in=grouped_order_ids, status=Order.STATUS_PLACED)
            .select_related('user', 'delivery_partner')
        )

    def _update_grouped_order_status(self, obj, approval_status, completed=False, delivery_partner=None):
        updates = {
            'approval_status': approval_status,
        }
        if approval_status == Order.APPROVAL_ACCEPTED:
            delivery_partner = delivery_partner or obj.delivery_partner
            if not delivery_partner:
                raise ValueError('A delivery partner must be selected before accepting the order.')
            delivery_assignment = self._build_delivery_assignment(obj, delivery_partner)
            updates.update(delivery_assignment)
            updates['delivery_partner'] = delivery_partner
            updates['completed'] = completed
            if completed:
                updates['delivery_status'] = 'Order delivered successfully.'
            else:
                updates['delivery_status'] = 'Order accepted by admin. ' + delivery_assignment['delivery_status']
        elif approval_status == Order.APPROVAL_REJECTED:
            updates.update({
                'delivery_partner': None,
                'delivery_agent_name': '',
                'delivery_agent_phone': '',
                'delivery_agent_vehicle': '',
                'estimated_delivery_minutes': 0,
                'estimated_delivery_time': None,
                'delivery_status': 'Order rejected by admin.',
                'completed': False,
            })
        else:
            updates.update({
                'delivery_partner': None,
                'delivery_agent_name': '',
                'delivery_agent_phone': '',
                'delivery_agent_vehicle': '',
                'estimated_delivery_minutes': 0,
                'estimated_delivery_time': None,
                'delivery_status': 'Awaiting admin approval.',
                'completed': False,
            })

        Order.objects.filter(
            order_code=obj.order_code,
            status=Order.STATUS_PLACED,
        ).update(**updates)

    def _build_delivery_assignment(self, obj, delivery_partner):
        assignment = self._delivery_assignment_for_order(delivery_partner)
        accepted_at = timezone.now()
        estimated_delivery_time = None
        if accepted_at:
            estimated_delivery_time = accepted_at + timedelta(minutes=assignment['estimated_delivery_minutes'])
        return {
            'delivery_agent_name': assignment['delivery_agent_name'],
            'delivery_agent_phone': assignment['delivery_agent_phone'],
            'delivery_agent_vehicle': assignment['delivery_agent_vehicle'],
            'estimated_delivery_minutes': assignment['estimated_delivery_minutes'],
            'estimated_delivery_time': estimated_delivery_time,
            'delivery_status': assignment['delivery_status'],
        }

    @staticmethod
    def _delivery_assignment_for_order(delivery_partner):
        from .views import get_delivery_assignment
        return get_delivery_assignment(delivery_partner)

    @admin.action(description='Accept selected orders')
    def accept_selected_orders(self, request, queryset):
        updated_count = 0
        for order in queryset:
            if not order.delivery_partner:
                self.message_user(
                    request,
                    f'Order {order.order_code} skipped. Please open it and select a delivery partner first.',
                    level=messages.WARNING,
                )
                continue
            self._update_grouped_order_status(
                order,
                Order.APPROVAL_ACCEPTED,
                completed=False,
                delivery_partner=order.delivery_partner,
            )
            updated_count += 1
        self.message_user(request, f'{updated_count} order(s) accepted.', level=messages.SUCCESS)

    @admin.action(description='Reject selected orders')
    def reject_selected_orders(self, request, queryset):
        updated_count = 0
        for order in queryset:
            self._update_grouped_order_status(order, Order.APPROVAL_REJECTED)
            updated_count += 1
        self.message_user(request, f'{updated_count} order(s) rejected.', level=messages.WARNING)

    def ordered_items(self, obj):
        items = Order.objects.filter(
            order_code=obj.order_code,
            status=Order.STATUS_PLACED,
        ).select_related('item')
        return ', '.join(f'{entry.item.name} x {entry.quantity}' for entry in items)

    ordered_items.short_description = 'Items'

    def completion_status_display(self, obj):
        if obj.approval_status == Order.APPROVAL_REJECTED:
            return 'Rejected'
        if obj.completed:
            return 'Delivered'
        if obj.approval_status == Order.APPROVAL_ACCEPTED:
            return 'Accepted, out for delivery'
        return 'Waiting for admin approval'

    completion_status_display.short_description = 'Completion Status'

    def expected_delivery_display(self, obj):
        if not obj.estimated_delivery_time:
            return '-'
        from django.utils import timezone
        local_estimated_time = timezone.localtime(obj.estimated_delivery_time)
        if obj.estimated_delivery_minutes:
            return f'{local_estimated_time:%d %b %Y, %I:%M %p} ({obj.estimated_delivery_minutes} min)'
        return f'{local_estimated_time:%d %b %Y, %I:%M %p}'

    expected_delivery_display.short_description = 'Expected Delivery'

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        if change and obj.status == Order.STATUS_PLACED and obj.order_code:
            completed = bool(form.cleaned_data.get('completed')) if hasattr(form, 'cleaned_data') else False
            delivery_partner = form.cleaned_data.get('delivery_partner') if hasattr(form, 'cleaned_data') else None
            self._update_grouped_order_status(
                obj,
                obj.approval_status,
                completed=completed,
                delivery_partner=delivery_partner,
            )
            return
        super().save_model(request, obj, form, change)


class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'account_type', 'is_staff', 'last_login', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_staff=True)

    def account_type(self, obj):
        if obj.is_superuser or obj.is_staff:
            return 'Backend Admin'
        return 'Customer'

    account_type.short_description = 'Account Type'


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


class CustomerLogin(User):
    class Meta:
        proxy = True
        app_label = 'hii'
        verbose_name = 'Customer Login'
        verbose_name_plural = 'Customer Logins'


@admin.register(CustomerLogin)
class CustomerLoginAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'last_login', 'date_joined', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-last_login', '-date_joined')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_staff=False, is_superuser=False)


class AutofillSafeAdminLoginForm(AdminAuthenticationForm):
    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'autocomplete': 'off',
            'autocapitalize': 'none',
            'spellcheck': 'false',
        })
        self.fields['password'].widget = forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
        })


_default_admin_login = admin.site.login


def isolated_admin_login(request, extra_context=None):
    if request.user.is_authenticated and not (request.user.is_staff or request.user.is_superuser):
        logout(request)
    return _default_admin_login(request, extra_context=extra_context)


admin.site.login = isolated_admin_login
admin.site.login_form = AutofillSafeAdminLoginForm
