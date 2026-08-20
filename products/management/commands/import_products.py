import os
from django.core.management.base import BaseCommand
from products.services import ProductImportService

class Command(BaseCommand):
    help = 'Import products from Excel file (e.g. Product List.xlsx)'

    def add_arguments(self, parser):
        parser.add_argument(
            'file_path',
            nargs='?',
            type=str,
            default='Product List.xlsx',
            help='Path to the Excel file to import (default: "Product List.xlsx")'
        )

    def handle(self, *args, **options):
        file_path = options['file_path']
        if not os.path.exists(file_path):
            # Check alternative locations
            if os.path.exists(f"/app/{file_path}"):
                file_path = f"/app/{file_path}"
            elif os.path.exists(f"/mnt/user-data/uploads/{file_path}"):
                file_path = f"/mnt/user-data/uploads/{file_path}"

        self.stdout.write(self.style.NOTICE(f"Importing products from {file_path}..."))
        try:
            summary = ProductImportService.import_from_excel(file_path)
            self.stdout.write(self.style.SUCCESS(
                f"\n=== Product Import Summary ===\n"
                f"Total Data Rows: {summary['total_rows']}\n"
                f"Successfully Imported / Updated: {summary['imported']}\n"
                f"Skipped Rows: {summary['skipped']}\n"
            ))
            if summary['total_errors'] > 0:
                self.stdout.write(self.style.WARNING(f"Total error rows encountered: {summary['total_errors']}"))
                for err in summary['errors']:
                    self.stdout.write(self.style.WARNING(f" - {err}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Import failed: {e}"))
            raise e
