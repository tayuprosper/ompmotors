from django.db import models

class Brand(models.Model):
    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    image = models.ImageField(upload_to="brands/", blank=True)

    def __str__(self):
        return self.name

# Create your models here.
class Category(models.Model):
    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    
    class Meta:
        verbose_name_plural = "categories"
        
        def __str__(self):
            return self.name


class Product(models.Model):
    name        = models.CharField(max_length=100)
    price_cents = models.IntegerField()
    image       = models.ImageField(upload_to="products/", blank=True)
    in_stock    = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        Category, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="products",
    )
    brand = models.ForeignKey(
        Brand, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="products",
    )
    def __str__(self):
        return self.name
    
    @property
    def price(self):
        return self.price_cents / 100


class Order(models.Model):
    
    STATUS_CHOICES = [("pending","Pending"), ("paid", "Paid")]
    
    stripe_session_id = models.CharField(max_length=255, blank=True)
    status            = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    total_cents       = models.IntegerField()
    email             = models.EmailField(blank=True)
    created_at        = models.DateTimeField(auto_now_add=True)
    shipping_name     = models.CharField(max_length=200, blank=True)
    shipping_address  = models.TextField(blank=True)
    
    def __str__(self):
        return f"Order {self.id}, ({self.status})"
    
    @property
    def total(self):
        return self.total_cents / 100
    
    
class OrderItem(models.Model):
    order       = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    name        = models.CharField(max_length=100)
    price_cents = models.IntegerField()
    quantity    = models.IntegerField()
    
    
    @property
    def line_total(self):
        return self.price_cents * self.quantity / 100
    
    
