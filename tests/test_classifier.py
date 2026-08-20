from django.test import TestCase
from django.test.utils import override_settings

from products.models import Product
from taxonomy.models import TaxonomyCategory, TaxonomyAttribute, TaxonomyAttributeValue
from classification.models import Classification, ClassificationStatus
from classification.services import ProductClassifier, tokenize, expand_tokens


class ClassifierTestCase(TestCase):
    def setUp(self):
        self.root_cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg",
            name="Home & Garden",
            path="Home & Garden"
        )
        self.furniture_cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-1",
            name="Furniture",
            parent=self.root_cat,
            path="Home & Garden > Furniture"
        )
        self.sofa_cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-1-1",
            name="Sofas & Couches",
            parent=self.furniture_cat,
            path="Home & Garden > Furniture > Sofas & Couches"
        )
        self.chair_cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-1-5",
            name="Dining Chairs",
            parent=self.furniture_cat,
            path="Home & Garden > Furniture > Dining Chairs"
        )
        self.desk_cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-1-9",
            name="Desks & Computer Desks",
            parent=self.furniture_cat,
            path="Home & Garden > Furniture > Desks & Computer Desks"
        )

        # Attributes for sofa
        self.color_attr = TaxonomyAttribute.objects.create(
            shopify_id="attr_color",
            name="Color",
            category=self.sofa_cat
        )
        self.val_blue = TaxonomyAttributeValue.objects.create(
            shopify_id="val_blue",
            attribute=self.color_attr,
            value="Blue"
        )
        self.val_white = TaxonomyAttributeValue.objects.create(
            shopify_id="val_white",
            attribute=self.color_attr,
            value="White"
        )

        self.classifier = ProductClassifier()

    def test_high_confidence_match(self):
        product = Product.objects.create(
            external_id="SKU-SOFA-01",
            title="Empower Velvet Sofa & Couch",
            description="Beautiful living room sofa with comfortable cushions and blue velvet upholstery.",
            product_type="Living Room > Sofas and Armchairs",
            brand="Modway",
            image_url="https://example.com/sofa.jpg"
        )

        classification = self.classifier.classify(product)
        self.assertEqual(classification.category, self.sofa_cat)
        self.assertGreaterEqual(classification.confidence, 0.85)
        self.assertEqual(classification.status, ClassificationStatus.COMPLETED)

        # Verify attribute extraction (Blue color extracted)
        attr_links = classification.classification_attributes.all()
        self.assertTrue(attr_links.filter(attribute_value__value="Blue").exists())

    def test_missing_description_weight_renormalization(self):
        """
        When description is missing, weights must renormalize across Title, Product Type, Brand.
        """
        product = Product.objects.create(
            external_id="SKU-SOFA-NODESC",
            title="Prospect Modern Velvet Loveseat Sofa",
            description=None,  # Missing signal!
            product_type="Living Room > Sofas",
            brand="Modway",
            image_url="https://example.com/sofa2.jpg"
        )

        classification = self.classifier.classify(product)
        self.assertEqual(classification.category, self.sofa_cat)
        self.assertGreater(classification.confidence, 0.70)
        self.assertIn(classification.status, [ClassificationStatus.COMPLETED, ClassificationStatus.MANUAL_REVIEW])

    def test_ambiguous_item_generates_manual_review_and_alternatives(self):
        product = Product.objects.create(
            external_id="SKU-AMBIGUOUS-01",
            title="Generic Modway Multi-Purpose Seating Unit",
            description="Versatile seating solution for room.",
            product_type="Living Room",
            brand="Modway"
        )

        classification = self.classifier.classify(product)
        self.assertLess(classification.confidence, 0.85)
        self.assertEqual(classification.status, ClassificationStatus.MANUAL_REVIEW)
        # Verify alternatives were saved
        alternatives = classification.alternative_categories.all()
        self.assertGreater(alternatives.count(), 0)

    def test_broken_or_missing_image_does_not_crash(self):
        product = Product.objects.create(
            external_id="SKU-NO-IMG",
            title="Executive Computer Desk",
            description="Sturdy home office desk with drawers.",
            product_type="Office Furniture > Computer Desks",
            brand="Modway",
            image_url="invalid://broken-url-unreachable"
        )

        classification = self.classifier.classify(product)
        self.assertEqual(classification.category, self.desk_cat)
        self.assertNotEqual(classification.status, ClassificationStatus.FAILED)
