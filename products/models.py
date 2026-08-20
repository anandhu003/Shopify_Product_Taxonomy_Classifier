from django.db import models

class Product(models.Model):
    external_id = models.CharField(
        max_length=255, 
        unique=True, 
        db_index=True, 
        help_text="Product Number / SKU"
    )
    title = models.CharField(max_length=500, help_text="Product Name")
    description = models.TextField(blank=True, null=True, help_text="Product Description")
    product_type = models.CharField(
        max_length=500, 
        blank=True, 
        null=True, 
        help_text="Combined Category and Sub Category"
    )
    brand = models.CharField(max_length=255, blank=True, null=True, default='Modway')
    image_url = models.URLField(max_length=2000, blank=True, null=True, help_text="Image 1 URL")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.external_id} - {self.title[:50]}"
