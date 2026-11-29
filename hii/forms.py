from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.utils.text import slugify
import re
from .models import Booking


DELIVERY_SERVICE_CENTER = 'Connaught Place, New Delhi'
DELIVERY_SERVICEABLE_AREAS = [
    'connaught place',
    'rajiv chowk',
    'barakhamba',
    'janpath',
    'mandi house',
    'paharganj',
    'karol bagh',
    'patel nagar',
    'india gate',
    'bangla sahib',
    'gol market',
    'new delhi',
    'cp',
]
DELIVERY_AREA_CHOICES = [
    ('connaught place', 'Connaught Place'),
    ('rajiv chowk', 'Rajiv Chowk'),
    ('barakhamba', 'Barakhamba Road'),
    ('janpath', 'Janpath'),
    ('mandi house', 'Mandi House'),
    ('paharganj', 'Paharganj'),
    ('karol bagh', 'Karol Bagh'),
    ('patel nagar', 'Patel Nagar'),
    ('india gate', 'India Gate'),
    ('bangla sahib', 'Bangla Sahib'),
    ('gol market', 'Gol Market'),
    ('new delhi', 'New Delhi'),
]
BOOKING_TIME_SLOTS = [
    ('11:00', '11:00 AM'),
    ('11:30', '11:30 AM'),
    ('12:00', '12:00 PM'),
    ('12:30', '12:30 PM'),
    ('13:00', '01:00 PM'),
    ('13:30', '01:30 PM'),
    ('14:00', '02:00 PM'),
    ('14:30', '02:30 PM'),
    ('15:00', '03:00 PM'),
    ('15:30', '03:30 PM'),
    ('16:00', '04:00 PM'),
    ('16:30', '04:30 PM'),
    ('17:00', '05:00 PM'),
    ('17:30', '05:30 PM'),
    ('18:00', '06:00 PM'),
    ('18:30', '06:30 PM'),
    ('19:00', '07:00 PM'),
    ('19:30', '07:30 PM'),
    ('20:00', '08:00 PM'),
    ('20:30', '08:30 PM'),
    ('21:00', '09:00 PM'),
    ('21:30', '09:30 PM'),
    ('22:00', '10:00 PM'),
    ('22:30', '10:30 PM'),
]


# =========================================================
# PHONE VALIDATION FIX
# =========================================================
def validate_phone_number(value):
    phone = ''.join(str(value).split())
    
    if not phone.isdigit():
        raise forms.ValidationError('Phone number must contain only digits.')
        
    # Changed from > 10 to != 10 so it rejects numbers less than 10 digits too
    if len(phone) != 10: 
        raise forms.ValidationError('Phone number must be exactly 10 digits.')
        
    return phone


class OrderForm(forms.Form):
    name = forms.CharField(max_length=100, label='Name')
    email = forms.EmailField(label='Email')
    phone = forms.CharField(max_length=15, label='Phone')
    area = forms.ChoiceField(choices=DELIVERY_AREA_CHOICES, label='Select Area')
    address = forms.CharField(max_length=200, label='Building No / Street')
    payment_method = forms.ChoiceField(
        choices=[
            ('cod', 'Cash on Delivery'),
            ('upi', 'PhonePe'),
        ],
        label='Payment Method',
        initial='cod',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Added minlength and pattern for strict 10-digit HTML5 validation
        self.fields['phone'].widget.attrs.update({
            'placeholder': '10-digit phone number',
            'autocomplete': 'tel',
            'maxlength': 10,
            'minlength': 10,
            'inputmode': 'numeric',
            'pattern': '[0-9]{10}',
        })
        
        self.fields['area'].widget.attrs.update({
            'class': 'form-control',
        })
        
        self.fields['payment_method'].widget.attrs.update({
            'class': 'form-control',
        })
        
        self.fields['address'].widget.attrs.update({
            'placeholder': 'Building no, street, landmark',
            'autocomplete': 'street-address',
        })

    def clean_phone(self):
        return validate_phone_number(self.cleaned_data['phone'])

    def clean_address(self):
        address = self.cleaned_data['address'].strip()
        if len(address) < 3:
            raise forms.ValidationError('Please enter building number or street details.')
        return address

    def get_full_delivery_address(self):
        area_value = self.cleaned_data['area']
        area_label = dict(DELIVERY_AREA_CHOICES).get(area_value, area_value)
        return f"{self.cleaned_data['address']}, {area_label}, New Delhi"


class BookingForm(forms.ModelForm):
    time = forms.ChoiceField(
        choices=BOOKING_TIME_SLOTS,
        label='Time',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields['name'].widget.attrs.update({
            'placeholder': 'Full name',
            'autocomplete': 'name',
        })
        
        self.fields['email'].widget.attrs.update({
            'placeholder': 'Email address',
            'autocomplete': 'email',
        })
        
        # Added minlength and pattern for strict 10-digit HTML5 validation
        self.fields['phone'].widget.attrs.update({
            'placeholder': '10-digit phone number',
            'autocomplete': 'tel',
            'maxlength': 10,
            'minlength': 10,
            'inputmode': 'numeric',
            'pattern': '[0-9]{10}',
        })
        
        self.fields['guests'].widget.attrs.update({
            'placeholder': 'Number of guests',
            'min': 1,
            'max': 20,
        })
        
        self.fields['date'].widget.attrs.update({
            'placeholder': 'Booking date',
        })
        
        self.fields['time'].widget.attrs.update({
            'autocomplete': 'off',
            'aria-label': 'Booking time',
        })
        
        self.fields['special_requests'].widget.attrs.update({
            'placeholder': 'Special requests, seating, or celebration notes',
        })

    class Meta:
        model = Booking
        fields = ['name', 'email', 'phone', 'guests', 'date', 'time', 'special_requests']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'guests': forms.NumberInput(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'time': forms.Select(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'special_requests': forms.Textarea(attrs={'placeholder': 'Any special requests...', 'class': 'form-control', 'rows': 4}),
        }

    def clean_phone(self):
        return validate_phone_number(self.cleaned_data['phone'])


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, label='Name')
    email = forms.EmailField(label='Email')
    subject = forms.CharField(max_length=200, label='Subject', required=False)
    message = forms.CharField(widget=forms.Textarea, label='Message')


class SignupForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['full_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].help_text = format_html(
            '<ul>'
            '<li>At least 8 characters</li>'
            '<li>Use letters</li>'
            '<li>Include at least one number</li>'
            '<li>Uppercase or special character recommended</li>'
            '</ul>'
        )
        self.fields['full_name'].widget.attrs.update({
            'placeholder': 'Enter your full name',
            'autocomplete': 'name',
        })
        self.fields['email'].widget.attrs.update({
            'placeholder': 'Enter your email',
            'autocomplete': 'email',
        })
        self.fields['password1'].widget.attrs.update({
            'placeholder': 'Create a password',
            'autocomplete': 'new-password',
        })
        self.fields['password2'].widget.attrs.update({
            'placeholder': 'Confirm your password',
            'autocomplete': 'new-password',
        })

    def clean_full_name(self):
        full_name = ' '.join(self.cleaned_data['full_name'].split())
        if len(full_name) < 2:
            raise forms.ValidationError('Full name is too short.')
        if not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", full_name):
            raise forms.ValidationError('Full name can contain only letters and spaces.')
        return full_name

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email

    def clean_password1(self):
        password = self.cleaned_data.get('password1', '')

        if len(password) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Za-z]', password):
            raise forms.ValidationError('Password must include at least one letter.')
        if not re.search(r'\d', password):
            raise forms.ValidationError('Password must include at least one number.')

        return password

    def save(self, commit=True):
        full_name = self.cleaned_data['full_name'].strip()
        email = self.cleaned_data['email'].strip().lower()

        base_username = slugify(full_name).replace('-', '') or email.split('@')[0]
        username = base_username
        counter = 1
        while User.objects.filter(username__iexact=username).exists():
            username = f'{base_username}{counter}'
            counter += 1

        user = super().save(commit=False)
        user.username = username
        user.email = email

        name_parts = full_name.split()
        if name_parts:
            user.first_name = name_parts[0]
            user.last_name = ' '.join(name_parts[1:])

        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Username or Email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'placeholder': 'Enter your username or email',
            'autocomplete': 'username',
        })
        self.fields['password'].widget.attrs.update({
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        })

    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if username and password:
            login_value = username.strip()
            actual_username = login_value

            try:
                actual_username = User.objects.get(email__iexact=login_value).username
            except User.DoesNotExist:
                user = User.objects.filter(username__iexact=login_value).first()
                if user:
                    actual_username = user.username

            self.user_cache = authenticate(
                self.request,
                username=actual_username,
                password=password,
            )

            if self.user_cache is None:
                raise forms.ValidationError(
                    'Invalid username/email or password.',
                    code='invalid_login',
                )
            if self.user_cache.is_staff or self.user_cache.is_superuser or self.user_cache.username.lower() == 'admin':
                raise forms.ValidationError(
                    'Admin account is not allowed on this login page.',
                    code='admin_login_blocked',
                )
            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data