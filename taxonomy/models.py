from django.db import models

class TaxonomyCategory(models.Model):
    shopify_id = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=255, db_index=True)
    parent = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='children'
    )
    path = models.TextField(db_index=True)

    class Meta:
        verbose_name = 'Taxonomy Category'
        verbose_name_plural = 'Taxonomy Categories'
        ordering = ['path']

    def __str__(self):
        return self.path or self.name


class TaxonomyAttribute(models.Model):
    shopify_id = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=255)
    category = models.ForeignKey(
        TaxonomyCategory, 
        on_delete=models.CASCADE, 
        related_name='attributes'
    )

    class Meta:
        verbose_name = 'Taxonomy Attribute'
        verbose_name_plural = 'Taxonomy Attributes'
        ordering = ['name']

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class TaxonomyAttributeValue(models.Model):
    shopify_id = models.CharField(max_length=100, blank=True, null=True)
    attribute = models.ForeignKey(
        TaxonomyAttribute, 
        on_delete=models.CASCADE, 
        related_name='values'
    )
    value = models.CharField(max_length=255)

    class Meta:
        verbose_name = 'Taxonomy Attribute Value'
        verbose_name_plural = 'Taxonomy Attribute Values'
        ordering = ['value']

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"
