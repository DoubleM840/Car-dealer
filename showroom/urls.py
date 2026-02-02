from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),

    # Auth
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Cars
    path('cars/', views.cars, name='cars'),
    path('book/<int:car_id>/', views.book_car, name='book_car'),

    # Payments
    path('payment/', views.payment, name='payment'),

    # Success + Receipt
    path('payment-success/<int:booking_id>/', views.payment_success, name='payment_success'),
    path('download-receipt/<str:booking_ref>/', views.download_receipt, name='download_receipt'),
]
