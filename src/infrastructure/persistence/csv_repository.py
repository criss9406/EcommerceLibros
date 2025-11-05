from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from domain.models import Product
from infrastructure.config.settings import Settings
from infrastructure.persistence.repository import Repository


class CSVRepository(Repository):
    def __init__(self, settings: Settings, logger) -> None:
        self.settings = settings
        self.logger = logger
        self.output_dir = Path(settings.output.dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_items(self, items: Iterable[Product]) -> None:
        path = self.output_dir / self.settings.output.filename
        is_new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow([
                    "title", "author", "price", "currency", "availability",
                    "url", "source", "isbn", "created_at",
                ])
            for p in items:
                writer.writerow([
                    p.title, p.author or "", str(p.price), p.currency, p.availability or "",
                    p.url, p.source, p.isbn or "", p.created_at.isoformat(),
                ])
        self.logger.info(f"Guardados resultados en {path}")


