import stripe
import json
from django.conf import settings
from django.http import HttpResponse
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from .models import Product, Order, OrderItem, Category, Brand


# Create your views here.

def product_list(request):
    products = Product.objects.filter(in_stock=True)

    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        )

    current = None
    slug = request.GET.get("category", "")
    if slug:
        current = Category.objects.filter(slug=slug).first()
        if current:
            products = products.filter(category=current)

    current_brand = None
    brand_slug = request.GET.get("brand", "")
    if brand_slug:
        current_brand = Brand.objects.filter(slug=brand_slug).first()
        if current_brand:
            products = products.filter(brand=current_brand)

    return render(request, "shop/product_list.html", {
        "products": products,
        "categories": Category.objects.all(),
        "brands": Brand.objects.all(),
        "current": current,
        "current_brand": current_brand,
        "q": q,
    })
    
def get_cart_items(request):
    cart = request.session.get("cart", {})
    items = []
    total_cents = 0
    for product_id, qty in cart.items():
        product = Product.objects.filter(id=product_id).first()
        if product:
            line_cents = product.price_cents * qty
            total_cents += line_cents
            items.append({"product": product, "qty": qty,"line": line_cents /100})
    return items, total_cents /100


def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart    = request.session.get("cart", {})
    key     = str(product_id)
    cart[key] = cart.get(key, 0) + 1
    request.session['cart'] = cart
    items, total = get_cart_items(request)
    
    return render(request, "shop/_cart_response.html", {"items": items, "total": total})

def cart_remove(request, product_id):
    cart = request.session.get("cart", {})
    key = str(product_id)
    if key in cart:
        cart[key] -= 1
        if cart[key] <= 0:
            del cart[key]
    request.session["cart"] = cart
    items, total = get_cart_items(request)
    return render(request, "shop/_cart_response.html", {"items": items, "total": total})



@require_POST
def checkout(request):
    items, total = get_cart_items(request)
    if not items:
        return redirect("product_list")

    email = request.POST.get("email", "").strip()
    try:
        validate_email(email)
    except ValidationError:
        return redirect("cart_details")
    stripe.api_key = settings.STRIPE_SECRET_KEY

    total_cents = sum(i["product"].price_cents * i["qty"] for i in items)
    order = Order.objects.create(total_cents=total_cents, email=email)

    line_items = []
    for item in items:
        OrderItem.objects.create(
            order=order,
            name=item["product"].name,
            price_cents=item["product"].price_cents,
            quantity=item["qty"],
        )
        line_items.append({
            "price_data": {
                "currency": "usd",
                "product_data": {"name": item["product"].name},
                "unit_amount": item["product"].price_cents,
            },
            "quantity": item["qty"],
        })

    session = stripe.checkout.Session.create(
        mode="payment",
        line_items=line_items,
        customer_email=email,
        client_reference_id=str(order.id),
        success_url=settings.SITE_URL + "/success/?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=settings.SITE_URL + "/",
        # shipping_address_collection={"allowed_countries": ["US","CA","UA"]},
    )

    order.stripe_session_id = session.id
    order.save()
    return redirect(session.url, code=303)

def success(request):
    session_id = request.GET.get("session_id", "")
    order = None
    if session_id:
        order = Order.objects.filter(stripe_session_id=session_id).first()
    if order:
        request.session["cart"] = {}
    return render(request, "shop/success.html", {"order": order})



@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

    try:
        stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except Exception as e:
        return HttpResponse(status=400)

    event = json.loads(payload)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        order_id = session.get("client_reference_id")
        order = Order.objects.filter(id=order_id).first()
        if order and session.get("payment_status") == "paid":
            order.status = "paid"
            details = session.get("customer_details") or {}
            order.email = details.get("email") or order.email
            shipping = (session.get("collected_information") or {}).get("shipping_details") or {}
            addr = shipping.get("address") or {}
            order.shipping_name = shipping.get("name") or ""
            order.shipping_address = ", ".join(
                filter(None, [
                    addr.get("line1"), addr.get("line2"), addr.get("city"),
                    addr.get("state"), addr.get("postal_code"), addr.get("country"),
                ])
            )
            order.save()

    return HttpResponse(status=200)

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, in_stock=True)

    similar = []
    if product.category:
        similar = list(
            Product.objects.filter(in_stock=True, category=product.category)
            .exclude(id=product.id)
            .order_by("-id")[:4]
        )

    if len(similar) < 4:
        used = [p.id for p in similar] + [product.id]
        others = (
            Product.objects.filter(in_stock=True)
            .exclude(id__in=used)
            .order_by("-id")[: 4 - len(similar)]
        )
        similar += list(others)

    return render(request, "shop/product_details.html", {
        "product": product,
        "similar": similar,
    }) 

def cart_details(request):
    items, total =get_cart_items(request)
    return render(request, "shop/cart.html", {"items": items, "total": total})


def order_lookup(request):
    order = None
    error = ""
    
    if request.method == "POST":
        number = request.POST.get("order_number", "").strip().lstrip("#")
        email  = request.POST.get("email", "").strip()
        if number.isdigit() and email:
            order = Order.objects.filter(id=int(number), email__iexact=email).first()
        if not order:
            error = "We could not find an order with those details."
    return render(request, "shop/order_lookup.html", {"order": order, "error": error})


