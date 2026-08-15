from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import User
from .forms import UserLoginForm, PatientRegistrationForm, UserProfileForm, MandatoryPasswordChangeForm

def user_login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data.get('user')
            remember_me = form.cleaned_data.get('remember_me')
            login(request, user)
            if not remember_me:
                request.session.set_expiry(0)
            
            # Check if doctor/user must change temporary password
            if getattr(user, 'must_change_password', False):
                messages.warning(request, "Xavfsizlik talabi: Iltimos, birinchi kirishda shaxsiy doimiy parolingizni belgilang.")
                return redirect('accounts:change_password')

            messages.success(request, f"Xush kelibsiz, {user.display_name}!")
            
            # Next url redirect if present
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('dashboard:redirect')
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def user_register_view(request):
    """
    Patient-only self-registration view.
    Ensures newly created user is strictly assigned role='patient'.
    """
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Ro'yxatdan o'tish muvaffaqiyatli yakunlandi! MedQueue Tashkent tizimiga xush kelibsiz.")
            return redirect('dashboard:redirect')
    else:
        form = PatientRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def change_password_view(request):
    """
    Mandatory password change view for users (e.g. newly created doctors).
    """
    user = request.user
    if request.method == 'POST':
        form = MandatoryPasswordChangeForm(request.POST)
        if form.is_valid():
            new_pass = form.cleaned_data['new_password']
            user.set_password(new_pass)
            user.must_change_password = False
            user.save(update_fields=['password', 'must_change_password'])
            
            # Maintain session login after password change
            update_session_auth_hash(request, user)
            messages.success(request, "Parolingiz muvaffaqiyatli o'zgartirildi! Tizimdan to'liq foydalanishingiz mumkin.")
            return redirect('dashboard:redirect')
    else:
        form = MandatoryPasswordChangeForm()

    return render(request, 'accounts/change_password.html', {'form': form, 'user': user})


def user_logout_view(request):
    logout(request)
    messages.info(request, "Tizimdan muvaffaqiyatli chiqdingiz.")
    return redirect('dashboard:landing')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil ma'lumotlaringiz muvaffaqiyatli saqlandi!")
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})
