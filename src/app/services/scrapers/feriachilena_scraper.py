from __future__ import annotations

from typing import List, Optional

from domain.models import Product
from infrastructure.http.fetcher import get_html
from infrastructure.parsing.feriachilena_parser import parse_product_list


class FeriaChilenaScraper:
    source_key = "feriachilena"

    def __init__(self, settings, logger) -> None:
        self.settings = settings
        self.logger = logger

    def discover(self, query: Optional[str], category: Optional[str], page: int = 1, limit: int = 50) -> List[Product]:
        # URL base mínima para demostración; se enriquecerá al migrar el parser real
        base_url = self.settings.sites.feriachilena.search_url
        url = base_url.format(query=(query or ""), page=page)
        html = get_html(url, self.settings, self.logger)
        products = parse_product_list(html, source=self.source_key, limit=limit)
        return products


