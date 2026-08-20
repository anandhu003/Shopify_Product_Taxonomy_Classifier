from django.contrib import admin
from .models import Classification, ClassificationAttribute, AlternativeCategory

class ClassificationAttributeInline(admin.TabularInline):
    model = ClassificationAttribute
    extra = 0

class AlternativeCategoryInline(admin.TabularInline):
    model = AlternativeCategory
    extra = 0

@admin.register(Classification)
class ClassificationAdmin(admin.ModelAdmin):
    list_display = ('product', 'category', 'confidence', 'status', 'updated_at')
    search_fields = ('product__external_id', 'product__title', 'category__name', 'category__path')
    list_filter = ('status', 'updated_at')
    inlines = [ClassificationAttributeInline, AlternativeCategoryInline]

@admin.register(ClassificationAttribute)
class ClassificationAttributeAdmin(admin.ModelAdmin):
    list_display = ('classification', 'attribute', 'attribute_value', 'confidence')

@admin.register(AlternativeCategory)
class AlternativeCategoryAdmin(admin.ModelAdmin):
    list_display = ('classification', 'category', 'confidence')
