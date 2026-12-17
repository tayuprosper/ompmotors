from django.contrib import admin
from .models import Product, Order, OrderItem, Category, Brand
# Register your models here.

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price_cents", "in_stock")
    list_editable = ("category", "price_cents", "in_stock")
    list_filter = ("category", "in_stock")
    list_display = ("name", "category", "brand", "price_cents", "in_stock")
    list_editable = ("category", "brand", "price_cents", "in_stock")
    list_filter = ("category", "brand", "in_stock")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    
    
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "total_cents", "email", "shipping_name", "created_at")
    inline       = [OrderItemInline]
    
    
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}