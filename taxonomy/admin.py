from django.contrib import admin
from .models import TaxonomyCategory, TaxonomyAttribute, TaxonomyAttributeValue

@admin.register(TaxonomyCategory)
class TaxonomyCategoryAdmin(admin.ModelAdmin):
    list_display = ('shopify_id', 'name', 'parent', 'path')
    search_fields = ('shopify_id', 'name', 'path')
    list_filter = ('parent',)

@admin.register(TaxonomyAttribute)
class TaxonomyAttributeAdmin(admin.ModelAdmin):
    list_display = ('shopify_id', 'name', 'category')
    search_fields = ('name', 'category__name', 'category__path')

@admin.register(TaxonomyAttributeValue)
class TaxonomyAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('shopify_id', 'attribute', 'value')
    search_fields = ('value', 'attribute__name')
