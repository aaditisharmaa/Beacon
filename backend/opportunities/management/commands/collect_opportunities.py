"""
Management command to run the full opportunity discovery pipeline.
Usage: python manage.py collect_opportunities
"""

from django.core.management.base import BaseCommand

from opportunities.pipeline import run_all_collectors


class Command(BaseCommand):
    help = "Collect opportunities from all enabled sources"

    def handle(self, *args, **options):
        self.stdout.write("Starting opportunity collection...")
        summary = run_all_collectors()
        self.stdout.write(self.style.SUCCESS(
            f"Done. Total new: {summary['total_new']}"
        ))
        for src, stats in summary["sources"].items():
            msg = (
                f"  {src}: new={stats['new']} updated={stats['updated']} "
                f"dup={stats['duplicate']} expired={stats['expired']}"
            )
            if stats["success"]:
                self.stdout.write(self.style.SUCCESS(msg))
            else:
                self.stdout.write(self.style.ERROR(msg))
