from django.urls import path
from . import views
from django.views.generic import TemplateView

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("cart/add/<int:product_id>", views.cart_add, name="cart_add"),
    path("cart/remove/<int:product_id>", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("success/", views.success, name="success"),
    path("webhook/", views.stripe_webhook, name="stripe_webhook"),
    path("product/<int:product_id>", views.product_details, name="product_details"),
    path("cart/", views.cart_details, name="cart_details"),
    path("order/", views.order_lookup, name="order_lookup"),
    path("about/", TemplateView.as_view(template_name="shop/about.html"), name="about"),
    path("contact/", TemplateView.as_view(template_name="shop/contact.html"), name="contact"),
    path("shipping/", TemplateView.as_view(template_name="shop/shipping.html"), name="shipping"),
]