from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import redirect_to_login
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

User = get_user_model()


def role_required(*allowed_roles, approved_vendor=False):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if user.is_marketplace_admin:
                if User.Role.ADMIN not in allowed_roles:
                    return HttpResponseForbidden()
                return view_func(request, *args, **kwargs)

            if user.role not in allowed_roles or user.role == User.Role.ADMIN:
                return HttpResponseForbidden()

            if (
                approved_vendor
                and user.role == User.Role.VENDOR
                and not user.vendor_approved
            ):
                messages.error(
                    request,
                    'Your vendor account must be approved before you can sell.',
                )
                return redirect('dashboard')

            return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator
