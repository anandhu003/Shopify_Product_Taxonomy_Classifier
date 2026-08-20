from django.db import models
from products.models import Product
from taxonomy.models import TaxonomyCategory, TaxonomyAttribute, TaxonomyAttributeValue

class ClassificationStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    MANUAL_REVIEW = 'MANUAL_REVIEW', 'Manual Review'
    FAILED = 'FAILED', 'Failed'
    APPROVED = 'APPROVED', 'Approved'


class Classification(models.Model):
    product = models.OneToOneField(
        Product, 
        on_delete=models.CASCADE, 
        related_name='classification'
    )
    category = models.ForeignKey(
        TaxonomyCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='classifications'
    )
    confidence = models.FloatField(default=0.0)
    status = models.CharField(
        max_length=30, 
        choices=ClassificationStatus.choices, 
        default=ClassificationStatus.PENDING, 
        db_index=True
    )
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Classification'
        verbose_name_plural = 'Classifications'
        ordering = ['-updated_at']

    def __str__(self):
        cat_name = self.category.name if self.category else 'Unclassified'
        return f"{self.product.external_id} -> {cat_name} ({self.status}: {self.confidence:.2f})"


class ClassificationAttribute(models.Model):
    classification = models.ForeignKey(
        Classification, 
        on_delete=models.CASCADE, 
        related_name='classification_attributes'
    )
    attribute = models.ForeignKey(
        TaxonomyAttribute, 
        on_delete=models.CASCADE
    )
    attribute_value = models.ForeignKey(
        TaxonomyAttributeValue, 
        on_delete=models.CASCADE
    )
    confidence = models.FloatField(default=1.0)

    class Meta:
        verbose_name = 'Classification Attribute'
        verbose_name_plural = 'Classification Attributes'

    def __str__(self):
        return f"{self.attribute.name}: {self.attribute_value.value} ({self.confidence:.2f})"


class AlternativeCategory(models.Model):
    classification = models.ForeignKey(
        Classification, 
        on_delete=models.CASCADE, 
        related_name='alternative_categories'
    )
    category = models.ForeignKey(
        TaxonomyCategory, 
        on_delete=models.CASCADE
    )
    confidence = models.FloatField(default=0.0)

    class Meta:
        verbose_name = 'Alternative Category'
        verbose_name_plural = 'Alternative Categories'
        ordering = ['-confidence']

    def __str__(self):
        return f"{self.category.name} ({self.confidence:.2f})"
