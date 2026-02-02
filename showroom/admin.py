from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Car

@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'price')   # columns shown in admin list
    search_fields = ('name', 'brand')           # search by name or brand
