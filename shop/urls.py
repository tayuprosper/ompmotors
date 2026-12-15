from django.urls import path
from . import views

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("cart/add/<int:product_id>", views.cart_add, name="cart_add"),
    path("cart/remove/<int:product_id>", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("success/", views.success, name="success"),
    path("webhook/", views.stripe_webhook, name="stripe_webhook"),
]