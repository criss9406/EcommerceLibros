from __future__ import annotations

from typing import Iterable, List, Optional

from domain.models import Product
from infrastructure.persistence.repository import Repository
from infrastructure.persistence.csv_repository import CSVRepository
from infrastructure.config.settings import Settings
from app.services.site_registry import resolve_site


class ScrapingService:
    def __init__(self, settings: Settings, logger, repository: Repository | None = None) -> None:
        self.settings = settings
        self.logger = logger
        self.repository = repository or CSVRepository(settings, logger)

    def scrape_many(self, site_keys: Iterable[str], query: Optional[str], limit: int) -> List[Product]:
        results: List[Product] = []
        for site_key in site_keys:
            scraper = resolve_site(site_key, self.settings, self.logger)
            self.logger.info(f"Scraping sitio={site_key} query={query!r} limit={limit}")
            items = scraper.discover(query=query, category=None, page=1, limit=limit)
            results.extend(items)
        if results:
            self.repository.save_items(results)
        return results


