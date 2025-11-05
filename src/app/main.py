from __future__ import annotations

from typing import Iterable, Optional

from app.services.scraping_service import ScrapingService
from app.services.site_registry import get_registered_sites
from infrastructure.config.settings import Settings
from infrastructure.logging.logger import get_logger


def run(query: Optional[str] = None,
        sites: Optional[Iterable[str]] = None,
        limit: int = 50) -> None:
    """Punto de entrada programático: ejecuta scraping sobre uno o varios sitios."""
    logger = get_logger()
    settings = Settings()  # carga configuración por defecto

    available = get_registered_sites()
    selected = list(sites) if sites else list(available.keys())
    unknown = [s for s in selected if s not in available]
    if unknown:
        raise ValueError(f"Sitios no registrados: {unknown}. Disponibles: {list(available.keys())}")

    service = ScrapingService(settings=settings, logger=logger)
    service.scrape_many(site_keys=selected, query=query, limit=limit)


if __name__ == "__main__":
    # Uso simple por defecto; la CLI formal puede ir en app/cli.py si se requiere
    run()


