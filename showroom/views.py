from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponse
from django.conf import settings
from collections import defaultdict
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from datetime import datetime
import os
import uuid

from .models import Car, Booking


# ==========================================================
# 🌐 PUBLIC PAGES
# ==========================================================

def home(request):
    """Home page displaying all available cars."""
    cars = Car.objects.all()
    return render(request, 'home.html', {'cars': cars})


def about(request):
    """About page."""
    return render(request, 'about.html')


def contact(request):
    """Contact page."""
    return render(request, 'contact.html')


# ==========================================================
# 🔐 AUTHENTICATION VIEWS
# ==========================================================

def register(request):
    """Handles new user registration with basic validation."""
    if request.method == "POST":
        name = request.POST.get("name")
        username = request.POST.get("username")
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        # Validation checks
        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return redirect("register")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered.")
            return redirect("register")

        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=name
        )

        login(request, user)
        messages.success(request, f"Welcome {name}, your account was created successfully!")
        return redirect("cars")

    return render(request, "register.html")


def login_view(request):
    """Custom login that supports 'next' redirect parameter."""
    next_url = request.POST.get('next') or request.GET.get('next')

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(next_url or "cars")
        else:
            messages.error(request, "Invalid username or password.")
            return redirect("login")

    return render(request, "login.html", {"next": next_url})


def logout_view(request):
    """Safe logout via GET and redirect to a chosen page."""
    if request.method == "GET":  # ✅ Prevents HTTP 405 errors
        logout(request)
        messages.success(request, "You have been logged out successfully.")
        next_page = request.GET.get('next', 'login')
        return redirect(next_page)

    return redirect("home")


# ==========================================================
# 🚗 CARS & BOOKINGS
# ==========================================================

@login_required
def cars(request):
    """Displays cars grouped by brand."""
    cars = Car.objects.all().order_by("brand", "name")
    brands = defaultdict(list)
    for car in cars:
        brands[car.brand].append(car)
    return render(request, "cars.html", {"brands": dict(brands)})


@login_required
def book_car(request, car_id):
    """Handles car booking and redirects to payment."""
    car = get_object_or_404(Car, id=car_id)
    booking_ref = str(uuid.uuid4()).split("-")[0].upper()

    booking = Booking.objects.create(
        user=request.user,
        car=car,
        booking_ref=booking_ref
    )

    payment_url = reverse('payment') + f"?booking_id={booking.id}"
    return redirect(payment_url)


# ==========================================================
# 💳 PAYMENT FLOW
# ==========================================================

@login_required
def payment(request):
    """Handles payment form and redirects to success page."""
    booking_id = request.GET.get('booking_id') or request.POST.get('booking_id')
    if not booking_id:
        messages.error(request, "No booking found.")
        return redirect('cars')

    booking = get_object_or_404(Booking, id=booking_id)
    car = booking.car

    if request.method == "POST":
        payment_method = request.POST.get("payment_method")
        card_name = request.POST.get("card_name")
        card_number = request.POST.get("card_number")
        expiry = request.POST.get("expiry")
        cvv = request.POST.get("cvv")

        # Validate card fields
        if payment_method == "card" and not all([card_name, card_number, expiry, cvv]):
            messages.error(request, "Please fill all payment fields.")
            return render(request, "payment.html", {"car": car, "booking": booking})

        # ✅ Payment successful
        messages.success(request, "Payment processed successfully! 🎉")
        return redirect(reverse('payment_success', args=[booking.id]))

    return render(request, "payment.html", {"car": car, "booking": booking})


@login_required
def payment_success(request, booking_id):
    """Displays payment confirmation and receipt download link."""
    booking = get_object_or_404(Booking, id=booking_id)
    return render(request, "payment_success.html", {
        "booking": booking,
        "booking_ref": booking.booking_ref
    })


# ==========================================================
# 🧾 RECEIPT (PDF DOWNLOAD)
# ==========================================================

@login_required
def download_receipt(request, booking_ref):
    """Generates and downloads booking receipt as a styled PDF."""
    booking = get_object_or_404(Booking, booking_ref=booking_ref)
    car = booking.car

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename=\"receipt_{booking_ref}.pdf\"'

    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    # ---------------------------
    # 1️⃣ Header & Branding
    # ---------------------------
    logo_path = os.path.join(settings.MEDIA_ROOT, "logo.png")
    if os.path.exists(logo_path):
        logo = ImageReader(logo_path)
        p.drawImage(logo, 50, height - 100, width=100, height=60, preserveAspectRatio=True)

    p.setFillColor(colors.HexColor("#2C3E50"))
    p.setFont("Helvetica-Bold", 18)
    p.drawString(180, height - 70, "Car Booking Receipt")

    p.setStrokeColor(colors.grey)
    p.line(50, height - 110, width - 50, height - 110)

    # ---------------------------
    # 2️⃣ Booking Details
    # ---------------------------
    p.setFillColor(colors.black)
    p.setFont("Helvetica", 12)

    p.drawString(50, height - 140, f"Booking Reference: {booking.booking_ref}")
    p.drawString(50, height - 160, f"Car: {car.brand} {car.name}")
    p.drawString(50, height - 180, f"Price Paid: ${car.price}")
    p.drawString(50, height - 200, f"Customer: {booking.user.first_name} ({booking.user.username})")
    p.drawString(50, height - 220, f"Date: {booking.created_at.strftime('%Y-%m-%d %H:%M:%S')}")

    # ---------------------------
    # 3️⃣ Car Image
    # ---------------------------
    if car.image:
        try:
            car_img_path = car.image.path
            if os.path.exists(car_img_path):
                car_img = ImageReader(car_img_path)
                img_width, img_height = (200, 120)
                p.drawImage(
                    car_img,
                    width - img_width - 50,
                    height - 300,
                    width=img_width,
                    height=img_height,
                    preserveAspectRatio=True,
                    anchor='nw'
                )
        except Exception as e:
            print("Car image error:", e)

    # ---------------------------
    # 4️⃣ Footer
    # ---------------------------
    p.setFont("Helvetica-Oblique", 10)
    p.setFillColor(colors.HexColor("#34495E"))
    p.drawString(50, 70, "Thank you for choosing our car services 🚘")
    p.drawString(50, 55, "For support, contact: support@cardealer.com")

    p.showPage()
    p.save()
    return response
