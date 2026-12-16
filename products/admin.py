from django.contrib import admin
from django.utils.html import format_html

from .models import Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    fields = ('image_preview', 'image', 'alt_text', 'sort_order')
    readonly_fields = ('image_preview',)

    @admin.display(description='Current image')
    def image_preview(self, obj):
        if not obj or not obj.image:
            return 'No image uploaded'
        return format_html(
            '<img src="{}" alt="" style="width: 72px; height: 72px; object-fit: cover; border-radius: 8px;">',
            obj.image.url,
        )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'image_preview',
        'name',
        'category',
        'price',
        'stock',
        'available',
        'vendor',
    )
    list_filter = ('category', 'available')
    search_fields = ('name', 'description', 'vendor__email')
    inlines = (ProductImageInline,)

    @admin.display(description='Image')
    def image_preview(self, obj):
        image = obj.primary_image
        if not image:
            return 'No image uploaded'
        return format_html(
            '<img src="{}" alt="" style="width: 48px; height: 48px; object-fit: cover; border-radius: 6px;">',
            image.image.url,
        )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('images')
