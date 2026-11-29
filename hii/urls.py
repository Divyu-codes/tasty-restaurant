from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .forms import LoginForm

urlpatterns = [
    path('', views.index, name='index'),
    path('menu/', views.menu, name='menu'),
    path('offers/happy-hours/', views.activate_happy_hours, name='activate_happy_hours'),
    path('offers/free-delivery/', views.activate_free_delivery, name='activate_free_delivery'),
    path('cart/', views.cart, name='cart'),
    path('add/<int:id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:id>/<str:action>/', views.update_cart_quantity, name='update_cart_quantity'),
    path('booking/', views.booking, name='booking'),
    path('contact/', views.contact, name='contact'),
    path('remove/<int:id>/', views.remove_from_cart, name='remove_from_cart'),
    path('about/', views.about, name='about'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html', authentication_form=LoginForm), name='login'),
    path('signup/', views.signup, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('bookings/', views.booking_list, name='booking_list'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('my-orders/status/', views.my_orders_status, name='my_orders_status'),
    path('payments/phonepe/return/', views.phonepe_return, name='phonepe_return'),

]
