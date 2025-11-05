from __future__ import annotations

from dataclasses import dataclass


@dataclass
class HTTPSettings:
    timeout_sec: float = 10.0
    user_agent: str = "Mozilla/5.0 (compatible; ScraperBot/1.0)"
    rate_limit_sleep_sec: float = 1.0
    max_retries: int = 3
    backoff_base_sec: float = 1.0
    respect_robots_txt: bool = True


@dataclass
class OutputSettings:
    dir: str = "data"
    filename: str = "resultados.csv"


@dataclass
class FeriaChilenaSettings:
    search_url: str = "https://www.feriachilenadellibro.cl/catalogsearch/result/?q={query}&p={page}"
    timeout_sec: float | None = None  # usa HTTPSettings.timeout_sec por defecto
    rate_limit_sleep_sec: float | None = None


@dataclass
class SitesSettings:
    feriachilena: FeriaChilenaSettings = FeriaChilenaSettings()


@dataclass
class Settings:
    http: HTTPSettings = HTTPSettings()
    output: OutputSettings = OutputSettings()
    sites: SitesSettings = SitesSettings()


