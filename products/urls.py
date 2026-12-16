from django.urls import path
from . import views

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('manage/', views.inventory, name='inventory'),
    path('manage/add/', views.create_product, name='create_product'),
    path('detail/<int:product_id>/', views.get_product, name='get_product'),
    path('manage/<int:product_id>/edit/', views.update_product, name='update_product'),
    path('manage/<int:product_id>/remove/', views.delete_product, name='delete_product'),
    path('manage/images/<int:image_id>/remove/', views.delete_product_image, name='delete_product_image'),
]