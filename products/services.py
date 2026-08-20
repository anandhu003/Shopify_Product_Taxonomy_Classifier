import logging
import openpyxl
from pathlib import Path
from django.db import transaction
from .models import Product
from classification.models import Classification, ClassificationStatus

logger = logging.getLogger(__name__)

class ProductImportService:
    @staticmethod
    def import_from_excel(file_path, chunk_size=500):
        """
        Imports products from Excel file (Sheet1) with fast transaction chunking
        and initializes PENDING classifications.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Product file not found at: {file_path}")

        logger.info(f"Loading workbook from {file_path}...")
        wb = openpyxl.load_workbook(filename=str(path), read_only=True, data_only=True)
        
        if 'Sheet1' in wb.sheetnames:
            ws = wb['Sheet1']
        else:
            ws = wb.active

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            raise ValueError("Excel sheet is completely empty.")

        # Clean and index header names (handling whitespace)
        col_index = {}
        for idx, col_name in enumerate(header_row):
            if col_name is not None:
                cleaned = str(col_name).strip()
                col_index[cleaned] = idx

        required_cols = ['Product Number', 'Product Name']
        for req in required_cols:
            if req not in col_index:
                raise ValueError(f"Required column '{req}' not found in header: {list(col_index.keys())}")

        total_rows = 0
        imported_count = 0
        skipped_count = 0
        errors = []

        batch_items = []

        def flush_batch(items):
            nonlocal imported_count, skipped_count
            if not items:
                return
            with transaction.atomic():
                for row_data in items:
                    try:
                        product, _ = Product.objects.update_or_create(
                            external_id=row_data['external_id'],
                            defaults={
                                'title': row_data['title'],
                                'description': row_data['description'],
                                'product_type': row_data['product_type'],
                                'brand': row_data['brand'],
                                'image_url': row_data['image_url'],
                            }
                        )
                        Classification.objects.get_or_create(
                            product=product,
                            defaults={
                                'status': ClassificationStatus.PENDING,
                                'confidence': 0.0,
                            }
                        )
                        imported_count += 1
                    except Exception as ex:
                        skipped_count += 1
                        errors.append(f"Product {row_data['external_id']}: {str(ex)}")

        for row_idx, row in enumerate(rows_iter, start=2):
            total_rows += 1
            try:
                prod_num_idx = col_index.get('Product Number')
                external_id_val = row[prod_num_idx] if prod_num_idx is not None and prod_num_idx < len(row) else None
                
                if not external_id_val or not str(external_id_val).strip():
                    skipped_count += 1
                    errors.append(f"Row {row_idx}: Missing 'Product Number' (external_id). Skipped.")
                    continue

                external_id = str(external_id_val).strip()

                title_idx = col_index.get('Product Name')
                title_val = row[title_idx] if title_idx is not None and title_idx < len(row) else ""
                title = str(title_val).strip() if title_val else "Untitled Product"

                desc_idx = col_index.get('Product Description')
                desc_val = row[desc_idx] if desc_idx is not None and desc_idx < len(row) else None
                description = str(desc_val).strip() if desc_val else None

                cat_idx = col_index.get('Product Category')
                subcat_idx = col_index.get('Product Sub Category')
                cat_val = str(row[cat_idx]).strip() if cat_idx is not None and cat_idx < len(row) and row[cat_idx] else ""
                subcat_val = str(row[subcat_idx]).strip() if subcat_idx is not None and subcat_idx < len(row) and row[subcat_idx] else ""

                if cat_val and subcat_val:
                    product_type = f"{cat_val} > {subcat_val}"
                elif cat_val:
                    product_type = cat_val
                elif subcat_val:
                    product_type = subcat_val
                else:
                    product_type = None

                img_idx = col_index.get('Image 1')
                img_val = row[img_idx] if img_idx is not None and img_idx < len(row) else None
                image_url = str(img_val).strip() if img_val else None

                batch_items.append({
                    'external_id': external_id,
                    'title': title,
                    'description': description,
                    'product_type': product_type,
                    'brand': 'Modway',
                    'image_url': image_url,
                })

                if len(batch_items) >= chunk_size:
                    flush_batch(batch_items)
                    batch_items = []
                    logger.info(f"Imported {imported_count}/{total_rows} rows so far...")

            except Exception as e:
                skipped_count += 1
                err_msg = f"Row {row_idx}: {str(e)}"
                errors.append(err_msg)
                logger.error(err_msg)

        if batch_items:
            flush_batch(batch_items)

        wb.close()

        summary = {
            'total_rows': total_rows,
            'imported': imported_count,
            'skipped': skipped_count,
            'errors': errors[:20],
            'total_errors': len(errors)
        }
        logger.info(f"Product import finished: {summary['imported']} imported, {summary['skipped']} skipped out of {summary['total_rows']} total.")
        return summary
