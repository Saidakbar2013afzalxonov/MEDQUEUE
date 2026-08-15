import secrets
import string
from django import forms
from django.contrib.auth import authenticate
from .models import User
from clinics.models import Clinic, Department
from doctors.models import Doctor, Specialty

class UserLoginForm(forms.Form):
    username_or_phone = forms.CharField(
        label="Telefon yoki Foydalanuvchi nomi",
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '+998 90 123 45 67 yoki username',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        label="Parol",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '••••••••',
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        label="Eslab qolish",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def clean(self):
        cleaned_data = super().clean()
        username_or_phone = cleaned_data.get('username_or_phone')
        password = cleaned_data.get('password')

        if username_or_phone and password:
            user = None
            if User.objects.filter(phone_number=username_or_phone).exists():
                u_obj = User.objects.get(phone_number=username_or_phone)
                user = authenticate(username=u_obj.username, password=password)
            elif User.objects.filter(email=username_or_phone).exists():
                u_obj = User.objects.filter(email=username_or_phone).first()
                user = authenticate(username=u_obj.username, password=password)
            else:
                user = authenticate(username=username_or_phone, password=password)

            if not user:
                raise forms.ValidationError("Telefon/Foydalanuvchi nomi yoki parol noto'g'ri kiritildi.")
            cleaned_data['user'] = user

        return cleaned_data


class PatientRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=50,
        label="Ismingiz",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Masalan: Anvar'})
    )
    last_name = forms.CharField(
        max_length=50,
        label="Familiyangiz",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Masalan: Rahimov'})
    )
    phone_number = forms.CharField(
        max_length=20,
        label="Telefon raqamingiz",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+998 90 123 45 67'})
    )
    email = forms.EmailField(
        required=False,
        label="Elektron pochta (ixtiyoriy)",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'example@mail.uz'})
    )
    password = forms.CharField(
        label="Parol",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Kamida 6 ta belgi'})
    )
    password_confirm = forms.CharField(
        label="Parolni tasdiqlang",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Parolni qayta tering'})
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'phone_number',
            'email', 'gender', 'birth_date', 'blood_group', 'address'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'anvar_rahimov'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Toshkent sh., Chilonzor tumani'}),
        }

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone and User.objects.filter(phone_number=phone).exists():
            raise forms.ValidationError("Bu telefon raqami allaqachon ro'yxatdan o'tgan.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password')
        p2 = cleaned_data.get('password_confirm')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Kiritilgan parollar bir-biriga mos kelmadi.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        user.role = 'patient' # Strictly enforce patient role
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'phone_number',
            'gender', 'birth_date', 'blood_group', 'address',
            'allergies', 'chronic_diseases', 'emergency_contact_name', 'emergency_contact_phone',
            'avatar'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'allergies': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Dori vositalari yoki oziq-ovqatga allergiya...'}),
            'chronic_diseases': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Gipertoniya, Qandli diabet va h.k.'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Masalan: Turmush o\'rtog\'i / Ota-ona'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+998 90 987 65 43'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }


# ==============================================================================
# MANDATORY PASSWORD CHANGE FORM (FOR DOCTORS ON FIRST LOGIN)
# ==============================================================================

class MandatoryPasswordChangeForm(forms.Form):
    new_password = forms.CharField(
        label="Yangi Shaxsiy Parol",
        widget=forms.PasswordInput(attrs={'class': 'form-control form-control-lg', 'placeholder': 'Kamida 6 ta belgi'})
    )
    confirm_password = forms.CharField(
        label="Yangi Parolni Tasdiqlang",
        widget=forms.PasswordInput(attrs={'class': 'form-control form-control-lg', 'placeholder': 'Parolni qayta tering'})
    )

    def clean_new_password(self):
        p = self.cleaned_data.get('new_password')
        if len(p) < 6:
            raise forms.ValidationError("Parol kamida 6 ta belgidan iborat bo'lishi kerak.")
        return p

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('new_password')
        p2 = cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Kiritilgan yangi parollar bir-biriga mos kelmadi.")
        return cleaned_data


# ==============================================================================
# ADMIN DOCTOR MANAGEMENT FORMS (ONLY ADMIN CAN CREATE/MANAGE DOCTORS)
# ==============================================================================

def generate_secure_password(length=12):
    """Generates a secure random password using Python secrets module."""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    while True:
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in "!@#$%^&*" for c in password)):
            return password


class AdminDoctorCreateForm(forms.Form):
    first_name = forms.CharField(
        label="Ismi",
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Jamshid'})
    )
    last_name = forms.CharField(
        label="Familiyasi",
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Karimov'})
    )
    phone_number = forms.CharField(
        label="Telefon raqami",
        max_length=25,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+998 90 123 45 67'})
    )
    username = forms.CharField(
        label="Login (Username — bo'sh qoldirilsa avtomatik generatsiya qilinadi)",
        required=False,
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'dr_jamshid (ixtiyoriy)'})
    )
    email = forms.EmailField(
        label="Elektron pochta (ixtiyoriy)",
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'doctor@medqueue.uz'})
    )
    avatar = forms.ImageField(
        label="Shifokor Rasmi (ixtiyoriy)",
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )
    gender = forms.ChoiceField(
        label="Jinsi",
        choices=User.GENDER_CHOICES,
        initial='male',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    # Doctor Profile Details
    clinic = forms.ModelChoiceField(
        label="Klinika",
        queryset=Clinic.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    specialties = forms.ModelMultipleChoiceField(
        label="Mutaxassisliklar",
        queryset=Specialty.objects.all(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '4'})
    )
    title = forms.CharField(
        label="Ilmiy unvoni / Toifasi",
        initial="Oliy toifali shifokor",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Katta kardiolog, t.f.n.'})
    )
    room_number = forms.CharField(
        label="Xona raqami",
        initial="204-xona",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '204-xona'})
    )
    experience_years = forms.IntegerField(
        label="Tajriba (yil)",
        initial=8,
        min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    consultation_fee = forms.DecimalField(
        label="Qabul narxi (so'm)",
        initial=150000,
        max_digits=10,
        decimal_places=0,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    avg_consultation_time = forms.IntegerField(
        label="O'rtacha ko'rik vaqti (daqiqa)",
        initial=15,
        min_value=5,
        max_value=120,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    queue_prefix = forms.CharField(
        label="Navbat prefiksi (A, B, K...)",
        initial="A",
        max_length=5,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'A'})
    )
    bio = forms.CharField(
        label="Qisqacha ma'lumot (Bio)",
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone and User.objects.filter(phone_number=phone).exists():
            raise forms.ValidationError("Bu telefon raqami bilan foydalanuvchi allaqachon mavjud.")
        return phone

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError("Bu username bilan foydalanuvchi allaqachon mavjud.")
        return username


class AdminDoctorEditForm(forms.ModelForm):
    first_name = forms.CharField(label="Ism", max_length=50, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(label="Familiya", max_length=50, widget=forms.TextInput(attrs={'class': 'form-control'}))
    phone_number = forms.CharField(label="Telefon", max_length=25, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(label="Email", required=False, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    avatar = forms.ImageField(label="Rasm", required=False, widget=forms.FileInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Doctor
        fields = [
            'clinic', 'specialties', 'title', 'room_number',
            'experience_years', 'consultation_fee', 'avg_consultation_time',
            'queue_prefix', 'current_status', 'is_active_today', 'bio'
        ]
        widgets = {
            'clinic': forms.Select(attrs={'class': 'form-select'}),
            'specialties': forms.SelectMultiple(attrs={'class': 'form-select', 'size': '4'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'room_number': forms.TextInput(attrs={'class': 'form-control'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control'}),
            'consultation_fee': forms.NumberInput(attrs={'class': 'form-control'}),
            'avg_consultation_time': forms.NumberInput(attrs={'class': 'form-control'}),
            'queue_prefix': forms.TextInput(attrs={'class': 'form-control'}),
            'current_status': forms.Select(attrs={'class': 'form-select'}),
            'is_active_today': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['phone_number'].initial = self.instance.user.phone_number
            self.fields['email'].initial = self.instance.user.email


class AdminResetPasswordForm(forms.Form):
    new_password = forms.CharField(
        label="Yangi Parol",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Yangi parolni kiriting'})
    )
    confirm_password = forms.CharField(
        label="Parolni Tasdiqlang",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Parolni qayta kiriting'})
    )

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('new_password')
        p2 = cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Parollar bir-biriga mos kelmadi.")
        return cleaned_data
