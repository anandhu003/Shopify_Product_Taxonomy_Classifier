from io import StringIO
from django.test import TestCase
from django.core.management import call_command

from products.models import Product
from taxonomy.models import TaxonomyCategory
from classification.models import Classification, ClassificationStatus


class BatchProcessingTestCase(TestCase):
    def setUp(self):
        self.cat = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-sofa",
            name="Sofas & Couches",
            path="Home & Garden > Furniture > Sofas & Couches"
        )
        # Pending product
        self.p_pending = Product.objects.create(
            external_id="BATCH-PENDING-01",
            title="Cozy Living Room Sofa",
            product_type="Living Room > Sofas"
        )
        Classification.objects.create(
            product=self.p_pending,
            status=ClassificationStatus.PENDING
        )

        # Already approved product (should be skipped on rerun)
        self.p_approved = Product.objects.create(
            external_id="BATCH-APPROVED-01",
            title="Approved Dining Chair",
            product_type="Dining Chairs"
        )
        Classification.objects.create(
            product=self.p_approved,
            category=self.cat,
            confidence=1.0,
            status=ClassificationStatus.APPROVED
        )

    def test_process_products_resumability(self):
        out = StringIO()
        call_command('process_products', batch_size=10, stdout=out)
        
        output_str = out.getvalue()
        self.assertIn("Batch Classification Complete", output_str)
        self.assertIn("Total Processed: 1", output_str)

        # Verify pending was processed
        self.p_pending.classification.refresh_from_db()
        self.assertIn(
            self.p_pending.classification.status,
            [ClassificationStatus.COMPLETED, ClassificationStatus.MANUAL_REVIEW]
        )

        # Verify approved was NOT overwritten
        self.p_approved.classification.refresh_from_db()
        self.assertEqual(self.p_approved.classification.status, ClassificationStatus.APPROVED)

        # Running again should process 0 items (true resumability)
        out2 = StringIO()
        call_command('process_products', stdout=out2)
        self.assertIn("No pending or failed products to process", out2.getvalue())
