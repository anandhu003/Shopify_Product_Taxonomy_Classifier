from django.core.management.base import BaseCommand
from taxonomy.services import TaxonomyService

class Command(BaseCommand):
    help = 'Import official Shopify product taxonomy hierarchy and attributes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fixture',
            type=str,
            help='Path to a custom JSON taxonomy fixture',
            default=None
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting Shopify taxonomy import..."))
        fixture_path = options.get('fixture')
        try:
            summary = TaxonomyService.import_taxonomy(fixture_path)
            self.stdout.write(self.style.SUCCESS(
                f"Successfully imported taxonomy!\n"
                f" - Total Categories: {summary['total_categories']} ({summary['categories_created']} created, {summary['categories_updated']} updated)\n"
                f" - Attributes created/ensured: {summary['attributes_imported']}\n"
                f" - Attribute Values created/ensured: {summary['values_imported']}"
            ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error importing taxonomy: {e}"))
            raise e
