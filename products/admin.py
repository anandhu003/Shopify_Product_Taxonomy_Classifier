from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('external_id', 'title', 'brand', 'product_type', 'created_at')
    search_fields = ('external_id', 'title', 'product_type', 'brand')
    list_filter = ('brand',)
    readonly_fields = ('created_at', 'updated_at')
