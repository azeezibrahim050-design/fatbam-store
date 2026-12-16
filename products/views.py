from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser

from .forms import ProductForm, ProductImageUploadForm
from .image_utils import optimize_product_image
from .models import Category, Product, ProductImage


def product_list(request):
    products = Product.objects.prefetch_related('images', 'vendor')
    if not (
        request.user.is_authenticated
        and request.user.is_marketplace_admin
    ):
        visible_products = Q(available=True, stock__gt=0) & (
            Q(vendor__isnull=True) | Q(vendor__vendor_approved=True)
        )
        if (
            request.user.is_authenticated
            and request.user.role == CustomUser.Role.VENDOR
        ):
            visible_products |= Q(vendor=request.user)
        products = products.filter(visible_products)

    search = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    if search:
        products = products.filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )
    if category in Category.values:
        products = products.filter(category=category)

    return render(request, 'products/product_list.html', {
        'products': products.order_by('-created_at'),
        'category_choices': Category.choices,
        'selected_category': category,
        'search_query': search,
    })


def get_product(request, product_id):
    product_query = Product.objects.prefetch_related('images', 'vendor')
    if not (
        request.user.is_authenticated
        and request.user.is_marketplace_admin
    ):
        public_product = Q(available=True, stock__gt=0) & (
            Q(vendor__isnull=True) | Q(vendor__vendor_approved=True)
        )
        if (
            request.user.is_authenticated
            and request.user.role == CustomUser.Role.VENDOR
        ):
            public_product |= Q(vendor=request.user)
        product_query = product_query.filter(public_product)

    product = get_object_or_404(product_query, pk=product_id)
    return render(request, 'products/product_detail.html', {'product': product})


@role_required(CustomUser.Role.VENDOR, CustomUser.Role.ADMIN)
def inventory(request):
    if request.user.is_marketplace_admin:
        products = Product.objects.all()
    else:
        products = Product.objects.filter(vendor=request.user)
    return render(request, 'products/inventory.html', {
        'products': products.prefetch_related('images').order_by('-updated_at'),
        'can_sell': (
            request.user.is_marketplace_admin or request.user.vendor_approved
        ),
    })


@role_required(
    CustomUser.Role.VENDOR,
    CustomUser.Role.ADMIN,
    approved_vendor=True,
)
def create_product(request):
    image_form = ProductImageUploadForm(
        request.POST or None,
        request.FILES or None,
    )
    form = ProductForm(request.POST or None)
    form_valid = form.is_valid()
    images_valid = image_form.is_valid()
    if request.method == 'POST' and form_valid and images_valid:
        try:
            optimized_images = [
                optimize_product_image(image)
                for image in image_form.cleaned_data['images']
            ]
        except ValidationError as error:
            image_form.add_error('images', error)
        else:
            product = form.save(commit=False)
            if not request.user.is_marketplace_admin:
                product.vendor = request.user
            product.save()
            _save_images(product, optimized_images)
            messages.success(request, 'Your product has been added.')
            return redirect('inventory')

    return render(request, 'products/product_form.html', {
        'form': form,
        'image_form': image_form,
        'page_title': 'Add a product',
    })


def _owned_product(request, product_id):
    if request.user.is_marketplace_admin:
        return get_object_or_404(Product, pk=product_id)
    return get_object_or_404(Product, pk=product_id, vendor=request.user)


def _save_images(product, images):
    next_order = product.images.count()
    for optimized in images:
        ProductImage.objects.create(
            product=product,
            image=optimized,
            alt_text=product.name,
            sort_order=next_order,
        )
        next_order += 1


@role_required(
    CustomUser.Role.VENDOR,
    CustomUser.Role.ADMIN,
    approved_vendor=True,
)
def update_product(request, product_id):
    product = _owned_product(request, product_id)
    image_form = ProductImageUploadForm(
        request.POST or None,
        request.FILES or None,
        existing_count=product.images.count(),
    )
    form = ProductForm(request.POST or None, instance=product)
    form_valid = form.is_valid()
    images_valid = image_form.is_valid()
    if request.method == 'POST' and form_valid and images_valid:
        try:
            optimized_images = [
                optimize_product_image(image)
                for image in image_form.cleaned_data['images']
            ]
        except ValidationError as error:
            image_form.add_error('images', error)
        else:
            form.save()
            _save_images(product, optimized_images)
            messages.success(request, 'Your product has been updated.')
            return redirect('inventory')
    return render(request, 'products/product_form.html', {
        'form': form,
        'image_form': image_form,
        'product': product,
        'page_title': 'Edit product',
    })


@require_POST
@role_required(
    CustomUser.Role.VENDOR,
    CustomUser.Role.ADMIN,
    approved_vendor=True,
)
def delete_product(request, product_id):
    product = _owned_product(request, product_id)
    product.available = False
    product.save(update_fields=['available', 'updated_at'])
    messages.success(request, 'The product is now hidden from the storefront.')
    return redirect('inventory')


@require_POST
@role_required(
    CustomUser.Role.VENDOR,
    CustomUser.Role.ADMIN,
    approved_vendor=True,
)
def delete_product_image(request, image_id):
    image = get_object_or_404(
        ProductImage.objects.select_related('product'),
        pk=image_id,
    )
    if not request.user.is_marketplace_admin and image.product.vendor_id != request.user.id:
        return HttpResponseForbidden()
    image.delete()
    messages.success(request, 'Product photo removed.')
    return redirect('update_product', product_id=image.product_id)
