import sys
import logging
from django.core.management.base import BaseCommand
from django.db import transaction
from products.models import Product
from taxonomy.models import TaxonomyCategory
from classification.models import Classification, ClassificationStatus
from classification.services import ProductClassifier

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Process pending and failed products through the taxonomy classifier'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=200,
            help='Batch size for database pagination (default: 200)'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help='Limit the total number of products to process in this run'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-process all products, including COMPLETED and APPROVED items'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        limit = options['limit']
        force = options['force']

        # Preload categories once for high-throughput batch classification
        categories = list(TaxonomyCategory.objects.all())
        classifier = ProductClassifier(categories=categories)

        if force:
            query = Product.objects.all()
            self.stdout.write(self.style.WARNING("Force mode enabled: Reprocessing all products."))
        else:
            # Resumable query: only PENDING, FAILED, or unclassified products
            query = Product.objects.filter(
                classification__status__in=[
                    ClassificationStatus.PENDING,
                    ClassificationStatus.FAILED
                ]
            )

        total_to_process = query.count()
        if limit:
            total_to_process = min(total_to_process, limit)
            query = query[:limit]

        if total_to_process == 0:
            self.stdout.write(self.style.SUCCESS("No pending or failed products to process. Batch is up to date."))
            return

        self.stdout.write(self.style.NOTICE(
            f"Starting classification batch: {total_to_process} products to process (batch size: {batch_size})...\n"
        ))

        completed_count = 0
        manual_review_count = 0
        failed_count = 0
        processed_count = 0

        product_ids = list(query.values_list('id', flat=True))

        for idx, product_id in enumerate(product_ids, start=1):
            try:
                product = Product.objects.select_related('classification').get(id=product_id)
                classification = classifier.classify(product)

                if classification.status == ClassificationStatus.COMPLETED:
                    completed_count += 1
                elif classification.status == ClassificationStatus.MANUAL_REVIEW:
                    manual_review_count += 1
                elif classification.status == ClassificationStatus.FAILED:
                    failed_count += 1

            except Exception as e:
                failed_count += 1
                logger.error(f"Unexpected error processing product ID {product_id}: {e}")

            processed_count += 1

            # Progress indicator every batch_size or at the end
            if processed_count % batch_size == 0 or processed_count == total_to_process:
                percent = (processed_count / total_to_process) * 100
                self.stdout.write(
                    f"Progress: [{processed_count}/{total_to_process}] ({percent:.1f}%) "
                    f"| Completed: {completed_count} | Manual Review: {manual_review_count} | Failed: {failed_count}"
                )

        self.stdout.write(self.style.SUCCESS(
            f"\n=== Batch Classification Complete ===\n"
            f"Total Processed: {processed_count}\n"
            f"Auto-Completed (Confidence >= {classifier.auto_approve_threshold}): {completed_count}\n"
            f"Needs Manual Review (Confidence < {classifier.auto_approve_threshold}): {manual_review_count}\n"
            f"Failed: {failed_count}\n"
        ))
