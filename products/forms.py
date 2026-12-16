from django import forms

from .models import Product

MAX_PRODUCT_IMAGES = 8
MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_IMAGE_SIDE = 6000


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        if isinstance(data, (list, tuple)):
            return [super(MultipleImageField, self).clean(item) for item in data]
        if data in self.empty_values:
            return []
        return [super().clean(data, initial)]


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ('name', 'description', 'price', 'stock', 'category', 'available')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'price': forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
            'stock': forms.NumberInput(attrs={'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].required = True


class ProductImageUploadForm(forms.Form):
    images = MultipleImageField(
        required=False,
        label='Product photos',
        help_text='Upload up to 8 JPEG, PNG, or WebP images, 5 MB each.',
    )

    def __init__(self, *args, existing_count=0, **kwargs):
        self.existing_count = existing_count
        super().__init__(*args, **kwargs)

    def clean_images(self):
        images = self.cleaned_data['images']
        if self.existing_count + len(images) > MAX_PRODUCT_IMAGES:
            raise forms.ValidationError(
                f'A product can have at most {MAX_PRODUCT_IMAGES} images.'
            )

        for image in images:
            if image.size > MAX_IMAGE_SIZE:
                raise forms.ValidationError('Each image must be 5 MB or smaller.')
            if max(image.image.size) > MAX_IMAGE_SIDE:
                raise forms.ValidationError(
                    f'Images must be no larger than {MAX_IMAGE_SIDE} pixels per side.'
                )
            if image.image.format not in {'JPEG', 'PNG', 'WEBP'}:
                raise forms.ValidationError(
                    'Use JPEG, PNG, or WebP images.'
                )
        return images
