from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login, name='login'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout, name='logout'),
    path(
        'vendors/<int:user_id>/approval/',
        views.approve_vendor,
        name='approve_vendor',
    ),
]