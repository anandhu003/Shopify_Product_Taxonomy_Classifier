from django.test import TestCase, Client
from django.urls import reverse

from products.models import Product
from taxonomy.models import TaxonomyCategory
from classification.models import Classification, ClassificationStatus


class ViewsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.category1 = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-1",
            name="Sofas",
            path="Home & Garden > Furniture > Sofas"
        )
        self.category2 = TaxonomyCategory.objects.create(
            shopify_id="gid://shopify/TaxonomyCategory/hg-2",
            name="Dining Chairs",
            path="Home & Garden > Furniture > Dining Chairs"
        )
        self.product = Product.objects.create(
            external_id="SKU-VIEW-01",
            title="Sample Sectional Sofa",
            product_type="Living Room > Sofas",
            brand="Modway"
        )
        self.classification = Classification.objects.create(
            product=self.product,
            category=self.category1,
            confidence=0.75,
            status=ClassificationStatus.MANUAL_REVIEW
        )

    def test_dashboard_view(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classification Dashboard")
        self.assertContains(response, "SKU-VIEW-01")

    def test_product_list_view(self):
        response = self.client.get(reverse('products:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sample Sectional Sofa")

        # Test filter tab
        resp_filter = self.client.get(reverse('products:list') + '?status=MANUAL_REVIEW')
        self.assertEqual(resp_filter.status_code, 200)
        self.assertContains(resp_filter, "Sample Sectional Sofa")

    def test_product_detail_view(self):
        response = self.client.get(reverse('products:detail', kwargs={'pk': self.product.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Suggested Classification")
        self.assertContains(response, "Sofas")
        self.assertContains(response, "Home &amp; Garden &gt; Furniture &gt; Sofas")

    def test_approve_action(self):
        url = reverse('classification:approve', kwargs={'pk': self.product.id})
        response = self.client.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 200)
        
        self.classification.refresh_from_db()
        self.assertEqual(self.classification.status, ClassificationStatus.APPROVED)

    def test_change_category_action(self):
        url = reverse('classification:change_category', kwargs={'pk': self.product.id})
        response = self.client.post(
            url,
            data={'category_id': self.category2.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)

        self.classification.refresh_from_db()
        self.assertEqual(self.classification.category, self.category2)
        self.assertEqual(self.classification.status, ClassificationStatus.APPROVED)
        self.assertEqual(self.classification.confidence, 1.0)

    def test_search_taxonomy_api(self):
        url = reverse('classification:search_taxonomy') + '?q=Sofas'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['results']), 1)
        self.assertEqual(data['results'][0]['name'], 'Sofas')
