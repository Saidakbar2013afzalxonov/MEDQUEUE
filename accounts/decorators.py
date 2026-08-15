from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied

def patient_required(view_func):
    """Decorator ensuring that only authenticated Patients (or Admins) can access the view."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Iltimos, avval tizimga kiring.")
            return redirect('accounts:login')
        
        if request.user.role != 'patient' and not request.user.is_admin_user:
            messages.error(request, "Ruxsat etilmagan! Ushbu sahifa faqat bemorlar uchun mo'ljallangan.")
            return redirect('dashboard:redirect')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def doctor_required(view_func):
    """Decorator ensuring that only authenticated Doctors can access the view."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Iltimos, avval shifokor hisobingiz bilan tizimga kiring.")
            return redirect('accounts:login')
        
        if not request.user.is_doctor and not request.user.is_admin_user:
            messages.error(request, "Ruxsat etilmagan! Ushbu sahifa faqat shifokorlar uchun mo'ljallangan.")
            return redirect('dashboard:redirect')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def admin_required(view_func):
    """Decorator ensuring that only authenticated Admins or Superusers can access the view."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Iltimos, avval administrator hisobingiz bilan tizimga kiring.")
            return redirect('accounts:login')
        
        if not request.user.is_admin_user:
            messages.error(request, "Ruxsat etilmagan! Ushbu sahifaga faqat administratorlar kirishi mumkin.")
            return redirect('dashboard:redirect')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view
