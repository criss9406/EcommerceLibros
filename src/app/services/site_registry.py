from __future__ import annotations

from typing import Callable, Dict

from infrastructure.config.settings import Settings


def _load_registry():
    # Import local para evitar ciclos de importación
    from app.services.scrapers.feriachilena_scraper import FeriaChilenaScraper
    return {
        "feriachilena": FeriaChilenaScraper,
        # "buscalibre": BuscaLibreScraper,  # futuro
    }


def get_registered_sites() -> Dict[str, type]:
    return _load_registry()


def resolve_site(site_key: str, settings: Settings, logger):
    registry = get_registered_sites()
    if site_key not in registry:
        raise KeyError(f"Sitio no registrado: {site_key}")
    cls = registry[site_key]
    return cls(settings=settings, logger=logger)


