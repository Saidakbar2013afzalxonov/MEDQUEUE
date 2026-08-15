from django.shortcuts import redirect
from django.urls import reverse

class MandatoryPasswordChangeMiddleware:
    """
    Middleware that enforces mandatory password change for users who have must_change_password=True.
    (e.g., newly created doctors with temporary passwords).
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and getattr(request.user, 'must_change_password', False):
            allowed_paths = [
                reverse('accounts:change_password'),
                reverse('accounts:logout'),
            ]
            
            # Allow static & media assets and allowed paths
            if not request.path.startswith('/static/') and not request.path.startswith('/media/') and request.path not in allowed_paths:
                return redirect('accounts:change_password')

        response = self.get_response(request)
        return response
