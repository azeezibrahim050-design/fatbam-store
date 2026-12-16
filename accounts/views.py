from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from orders.models import Order
from products.models import Product

from .decorators import role_required
from .forms import RegistrationForm
from .models import CustomUser


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        messages.success(request, 'Your account has been created.')
        return redirect('dashboard')
    return render(request, 'register.html', {'form': form})


def login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    form.fields['username'].label = 'Email'
    form.fields['username'].widget.attrs.update({
        'type': 'email',
        'autocomplete': 'email',
    })
    if request.method == 'POST' and form.is_valid():
        auth_login(request, form.get_user())
        next_url = request.POST.get('next', '')
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('dashboard')
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout(request):
    from django.contrib.auth import logout as auth_logout

    auth_logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    user = request.user
    if user.is_marketplace_admin:
        products = Product.objects.all()
        orders = Order.objects.all()
        context = {
            'product_count': products.count(),
            'order_count': orders.count(),
            'customer_count': CustomUser.objects.filter(
                role=CustomUser.Role.CUSTOMER,
            ).count(),
            'pending_vendors': CustomUser.objects.filter(
                role=CustomUser.Role.VENDOR,
                vendor_approved=False,
            ).count(),
            'vendors_waiting': CustomUser.objects.filter(
                role=CustomUser.Role.VENDOR,
                vendor_approved=False,
            ).order_by('created_at'),
            'is_admin': True,
        }
    elif user.role == CustomUser.Role.VENDOR:
        context = {
            'product_count': Product.objects.filter(vendor=user).count(),
            'order_count': Order.objects.filter(
                items__product__vendor=user,
            ).distinct().count(),
            'is_vendor': True,
        }
    else:
        context = {
            'order_count': Order.objects.filter(customer=user).count(),
            'is_customer': True,
        }
    return render(request, 'dashboard.html', context)


@role_required(CustomUser.Role.ADMIN)
@require_POST
def approve_vendor(request, user_id):
    vendor = get_object_or_404(
        CustomUser,
        pk=user_id,
        role=CustomUser.Role.VENDOR,
    )
    if request.method == 'POST':
        vendor.vendor_approved = not vendor.vendor_approved
        vendor.save(update_fields=['vendor_approved', 'updated_at'])
        state = 'approved' if vendor.vendor_approved else 'paused'
        messages.success(request, f'{vendor.email} has been {state}.')
    return redirect('dashboard')
