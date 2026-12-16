from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError


def optimize_product_image(uploaded_image):
    uploaded_image.seek(0)
    try:
        with Image.open(uploaded_image) as source:
            image = ImageOps.exif_transpose(source)
            image.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
            if 'A' in image.getbands():
                image = image.convert('RGBA')
            else:
                image = image.convert('RGB')
            output = BytesIO()
            image.save(output, format='WEBP', quality=85, method=6)
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise ValidationError('The uploaded image could not be processed.') from error
    finally:
        uploaded_image.seek(0)

    name = f'{Path(uploaded_image.name).stem[:100]}.webp'
    return ContentFile(output.getvalue(), name=name)
