from decimal import Decimal

from django.contrib import messages
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Prefetch, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from products.models import Product

from .models import Order, OrderItem


def _sellable_products():
    return Product.objects.filter(
        available=True,
        stock__gt=0,
    ).filter(
        Q(vendor__isnull=True) | Q(vendor__vendor_approved=True)
    )


@login_required
def order_list(request):
    user = request.user
    order_items = OrderItem.objects.select_related('product')
    if user.is_marketplace_admin:
        orders = Order.objects.all()
    elif user.role == CustomUser.Role.VENDOR:
        orders = Order.objects.filter(
            items__product__vendor=user,
        ).distinct()
        order_items = order_items.filter(product__vendor=user)
    elif user.role == CustomUser.Role.CUSTOMER:
        orders = Order.objects.filter(customer=user)
    else:
        return HttpResponseForbidden()

    orders = orders.prefetch_related(
        Prefetch('items', queryset=order_items, to_attr='visible_items')
    ).order_by('-created_at')
    order_rows = []
    for order in orders:
        items = order.visible_items
        subtotal = sum(
            (item.get_total() for item in items),
            Decimal('0.00'),
        )
        order_rows.append({
            'order': order,
            'items': items,
            'subtotal': subtotal,
        })
    return render(request, 'orders/order_list.html', {
        'order_rows': order_rows,
        'is_vendor': user.role == CustomUser.Role.VENDOR,
        'is_admin': user.is_marketplace_admin,
    })


@require_POST
@role_required(CustomUser.Role.CUSTOMER)
def add_to_cart(request, product_id):
    product = get_object_or_404(
        _sellable_products(),
        pk=product_id,
    )
    cart = request.session.get('cart', {})
    product_key = str(product.pk)
    try:
        quantity = int(cart.get(product_key, 0)) + 1
    except (TypeError, ValueError):
        messages.error(request, 'Your cart contained an invalid quantity.')
        cart.pop(product_key, None)
        request.session['cart'] = cart
        return redirect('cart')
    if quantity > product.stock:
        messages.error(request, f'Only {product.stock} units are available.')
    else:
        cart[product_key] = quantity
        request.session['cart'] = cart
        messages.success(request, f'{product.name} added to your cart.')
    return redirect('cart')


@require_GET
@role_required(CustomUser.Role.CUSTOMER)
def cart(request):
    cart_items = []
    total = Decimal('0.00')
    cart = request.session.get('cart', {})

    for product_id, quantity in cart.items():
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            messages.error(request, 'A cart item had an invalid quantity.')
            continue
        if quantity < 1:
            messages.error(request, 'A cart item had an invalid quantity.')
            continue
        product = get_object_or_404(
            _sellable_products(),
            pk=product_id,
        )
        subtotal = product.price * quantity
        total += subtotal
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })

    return render(request, 'orders/cart.html', {
        'cart_items': cart_items,
        'total': total,
        'checkout_enabled': settings.CHECKOUT_ENABLED,
    })


@require_POST
@role_required(CustomUser.Role.CUSTOMER)
def update_cart(request, product_id):
    cart = request.session.get('cart', {})
    key = str(product_id)
    if key not in cart:
        messages.error(request, 'That product is not in your cart.')
        return redirect('cart')
    try:
        quantity = int(request.POST.get('quantity', ''))
    except (TypeError, ValueError):
        messages.error(request, 'Enter a valid quantity.')
        return redirect('cart')

    product = get_object_or_404(
        _sellable_products(),
        pk=product_id,
    )
    if quantity < 1 or quantity > product.stock:
        messages.error(request, f'Choose a quantity between 1 and {product.stock}.')
    else:
        cart[key] = quantity
        request.session['cart'] = cart
        messages.success(request, 'Cart quantity updated.')
    return redirect('cart')


@require_POST
@role_required(CustomUser.Role.CUSTOMER)
def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    cart.pop(str(product_id), None)
    request.session['cart'] = cart
    messages.success(request, 'Product removed from your cart.')
    return redirect('cart')


@role_required(CustomUser.Role.CUSTOMER)
def checkout(request):
    if not settings.CHECKOUT_ENABLED:
        messages.error(
            request,
            'Checkout is temporarily unavailable while payment is configured.',
        )
        return redirect('cart')

    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')

    cart_items = []
    total = Decimal('0.00')
    for product_id, raw_quantity in cart.items():
        try:
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            messages.error(request, 'A cart item had an invalid quantity.')
            return redirect('cart')
        product = get_object_or_404(
            _sellable_products().select_related('vendor'),
            pk=product_id,
        )
        if quantity < 1 or quantity > product.stock:
            messages.error(
                request,
                f'Please update the quantity for {product.name}; '
                f'only {product.stock} are available.',
            )
            return redirect('cart')
        subtotal = product.price * quantity
        total += subtotal
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })

    if request.method == 'POST':
        address = request.POST.get('delivery_address', '').strip()
        if not address:
            messages.error(request, 'Enter a delivery address to continue.')
        else:
            with transaction.atomic():
                locked_products = {
                    product.pk: product
                    for product in Product.objects.select_for_update().select_related(
                        'vendor',
                    ).filter(
                        pk__in=[item['product'].pk for item in cart_items],
                    )
                }
                for item in cart_items:
                    product = locked_products[item['product'].pk]
                    if (
                        not product.available
                        or product.stock <= 0
                        or (
                            product.vendor_id
                            and not product.vendor.vendor_approved
                        )
                        or item['quantity'] > product.stock
                    ):
                        messages.error(
                            request,
                            f'{product.name} no longer has enough stock. '
                            'Please review your cart.',
                        )
                        return redirect('cart')

                locked_total = sum(
                    (
                        locked_products[item['product'].pk].price
                        * item['quantity']
                        for item in cart_items
                    ),
                    Decimal('0.00'),
                )
                order = Order.objects.create(
                    customer=request.user,
                    total_price=locked_total,
                    delivery_address=address,
                )
                for item in cart_items:
                    product = locked_products[item['product'].pk]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=item['quantity'],
                        price=product.price,
                    )
                    product.stock -= item['quantity']
                    product.save(update_fields=['stock', 'updated_at'])

            request.session['cart'] = {}
            messages.success(request, 'Your order has been placed.')
            return redirect('order_success', order_id=order.pk)

    return render(request, 'orders/checkout.html', {
        'cart_items': cart_items,
        'total': total,
    })


@login_required
def order_success(request, order_id):
    if request.user.role != CustomUser.Role.CUSTOMER:
        return HttpResponseForbidden()
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        pk=order_id,
        customer=request.user,
    )
    return render(request, 'orders/order_success.html', {'order': order})
