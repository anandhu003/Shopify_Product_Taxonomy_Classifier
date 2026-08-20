import tempfile
from pathlib import Path
import openpyxl
from django.test import TestCase

from products.models import Product
from products.services import ProductImportService
from classification.models import Classification, ClassificationStatus


class ProductImportTestCase(TestCase):
    def setUp(self):
        # Create a temporary excel file with test data
        self.temp_file = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        self.temp_path = self.temp_file.name
        self.temp_file.close()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Sheet1'

        headers = [
            'Product Number', 'Model Number', 'Product Category', 'Product Sub Category',
            'Collection Name', 'Color Collection', 'Product Color', 'Product Name',
            'Product Description ', 'Bullets', 'Set Includes', 'Product Weight', 'Materials',
            'Product Dimensions', 'Assembly Required', 'Is a Set', 'Stackable',
            'Country Of Origin', 'Item Cost', 'MAP', 'MSRP', 'Image 1'
        ]
        ws.append(headers)

        # Row 1: Valid complete row
        ws.append([
            'EEI-101-VAL', 'MOD101', 'Living Room', 'Sofas and Armchairs',
            'Empower', 'Blue', 'Azure Blue', 'Empower Channel Tufted Velvet Sofa',
            'A luxurious velvet sofa for modern living rooms.', 'Bullet 1', '', '100', 'Velvet',
            '80x35x32', 'Yes', 'No', 'No', 'CN', '300', '600', '900', 'https://example.com/img1.jpg'
        ])

        # Row 2: Missing optional description & subcategory (real dataset edge case)
        ws.append([
            'EEI-102-NODESC', 'MOD102', 'Living Room', None,
            'Prospect', 'White', 'White', 'Prospect Modern Loveseat',
            None, '', '', '50', '', '60x30x30', 'No', 'No', 'No', 'CN', '200', '400', '600', 'https://example.com/img2.jpg'
        ])

        # Row 3: Missing required Product Number (must be skipped)
        ws.append([
            None, 'MOD103', 'Dining', 'Dining Chairs',
            'Baron', 'Black', 'Black', 'Baron Tufted Dining Chair',
            'Dining chair description', '', '', '20', '', '', '', '', '', '', '', '', '', 'https://example.com/img3.jpg'
        ])

        wb.save(self.temp_path)
        wb.close()

    def tearDown(self):
        Path(self.temp_path).unlink(missing_ok=True)

    def test_import_valid_and_skipped_rows(self):
        summary = ProductImportService.import_from_excel(self.temp_path)
        self.assertEqual(summary['total_rows'], 3)
        self.assertEqual(summary['imported'], 2)
        self.assertEqual(summary['skipped'], 1)

        # Verify imported items in DB
        prod1 = Product.objects.get(external_id='EEI-101-VAL')
        self.assertEqual(prod1.title, 'Empower Channel Tufted Velvet Sofa')
        self.assertEqual(prod1.product_type, 'Living Room > Sofas and Armchairs')
        self.assertEqual(prod1.brand, 'Modway')
        self.assertEqual(prod1.image_url, 'https://example.com/img1.jpg')

        # Verify classification initialized to PENDING
        self.assertTrue(hasattr(prod1, 'classification'))
        self.assertEqual(prod1.classification.status, ClassificationStatus.PENDING)

        # Verify row with missing optional fields
        prod2 = Product.objects.get(external_id='EEI-102-NODESC')
        self.assertEqual(prod2.product_type, 'Living Room')
        self.assertIsNone(prod2.description)

    def test_duplicate_import_idempotence(self):
        # First import
        ProductImportService.import_from_excel(self.temp_path)
        self.assertEqual(Product.objects.count(), 2)

        # Second import of same file should update without creating duplicate rows
        summary2 = ProductImportService.import_from_excel(self.temp_path)
        self.assertEqual(summary2['imported'], 2)
        self.assertEqual(Product.objects.count(), 2)
