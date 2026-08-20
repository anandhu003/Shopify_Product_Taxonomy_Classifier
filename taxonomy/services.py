import json
import logging
import os
from pathlib import Path
from django.db import transaction
from .models import TaxonomyCategory, TaxonomyAttribute, TaxonomyAttributeValue

logger = logging.getLogger(__name__)

class TaxonomyService:
    @staticmethod
    def load_fixture_data(fixture_path=None):
        """Loads taxonomy data from JSON fixture."""
        if not fixture_path:
            base_dir = Path(__file__).resolve().parent
            fixture_path = base_dir / "fixtures" / "shopify_taxonomy_fixture.json"

        with open(fixture_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    @classmethod
    def import_taxonomy(cls, fixture_path=None):
        """
        Imports taxonomy categories, attributes, and attribute values idempotently.
        """
        data = cls.load_fixture_data(fixture_path)
        categories_data = data.get('categories', [])
        attributes_data = data.get('attributes', [])

        cat_created_count = 0
        cat_updated_count = 0
        attr_count = 0
        val_count = 0

        # Step 1: Create or update all categories (without parents first to avoid order issues)
        category_map = {}
        with transaction.atomic():
            for item in categories_data:
                shopify_id = item['id']
                name = item['name']
                path = item['path']
                cat, created = TaxonomyCategory.objects.update_or_create(
                    shopify_id=shopify_id,
                    defaults={'name': name, 'path': path}
                )
                category_map[shopify_id] = cat
                if created:
                    cat_created_count += 1
                else:
                    cat_updated_count += 1

            # Step 2: Set parent references
            for item in categories_data:
                parent_id = item.get('parent')
                if parent_id and parent_id in category_map:
                    cat = category_map[item['id']]
                    if cat.parent != category_map[parent_id]:
                        cat.parent = category_map[parent_id]
                        cat.save(update_fields=['parent'])

            # Step 3: Populate attributes and values for relevant leaf/sub categories
            for cat in TaxonomyCategory.objects.all():
                for attr_spec in attributes_data:
                    attr_name = attr_spec['name']
                    attr, attr_created = TaxonomyAttribute.objects.update_or_create(
                        category=cat,
                        name=attr_name,
                        defaults={'shopify_id': f"{cat.shopify_id}_{attr_name.lower().replace(' ', '_')}"}
                    )
                    if attr_created:
                        attr_count += 1

                    for val_str in attr_spec.get('values', []):
                        val, val_created = TaxonomyAttributeValue.objects.update_or_create(
                            attribute=attr,
                            value=val_str,
                            defaults={'shopify_id': f"{attr.shopify_id}_{val_str.lower().replace(' ', '_')}"}
                        )
                        if val_created:
                            val_count += 1

        summary = {
            'categories_created': cat_created_count,
            'categories_updated': cat_updated_count,
            'total_categories': len(category_map),
            'attributes_imported': attr_count,
            'values_imported': val_count
        }
        logger.info(f"Taxonomy import complete: {summary}")
        return summary
