from .models import Category

def cart_count(request):
    cart = request.session.get("cart", {})
    return { "cart_count" : sum(cart.values())}

def categories(request):
    return {"nav_categories": Category.objects.all()}