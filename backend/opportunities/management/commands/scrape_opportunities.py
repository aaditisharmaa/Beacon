"""
Feature 15: Real opportunity scraper using BeautifulSoup
Scrapes Unstop (hackathons/internships) and Devfolio (hackathons)
Run: python manage.py scrape_opportunities
"""
import re
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from django.utils import timezone

from opportunities.models import Opportunity


def scrape_unstop():
    """Scrapes Unstop /hackathons page — basic example, real scraping needs adjustments."""
    items = []
    try:
        r = requests.get("https://unstop.com/hackathons", timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return items

        soup = BeautifulSoup(r.text, "html.parser")
        # This is a placeholder — actual DOM structure needs inspection
        # Unstop uses dynamic JS rendering, so BeautifulSoup alone won't work well
        # For demo, we return empty list
        # Real implementation would use Selenium or Playwright
    except Exception:
        pass
    return items


def scrape_devfolio():
    """Scrapes Devfolio — same issue, needs Selenium for JS-rendered content."""
    items = []
    # Placeholder
    return items


class Command(BaseCommand):
    help = "Scrapes real opportunities from Unstop and Devfolio"

    def handle(self, *args, **options):
        self.stdout.write("Scraping opportunities...")

        # Note: Real scraping of these sites requires:
        # 1. Selenium/Playwright (they use heavy JS rendering)
        # 2. Rate limiting / proxies to avoid blocks
        # 3. Regular updates as DOM structure changes

        # For now, we just demonstrate the structure:
        scraped = scrape_unstop() + scrape_devfolio()

        if not scraped:
            self.stdout.write(
                self.style.WARNING(
                    "No items scraped. Unstop & Devfolio require Selenium. "
                    "Keeping existing sample data intact."
                )
            )
            return

        # Insert scraped items into DB
        for item in scraped:
            Opportunity.objects.update_or_create(
                url=item["url"],
                defaults={
                    "title": item["title"],
                    "kind": item["kind"],
                    "source": item["source"],
                    "skill_tags": item["skill_tags"],
                    "deadline": item["deadline"],
                },
            )

        self.stdout.write(self.style.SUCCESS(f"Scraped {len(scraped)} opportunities"))
