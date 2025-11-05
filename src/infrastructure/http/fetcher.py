from __future__ import annotations

from typing import Optional

import requests

from infrastructure.config.settings import Settings
from infrastructure.http.client import SimpleHttpClient


def get_html(url: str, settings: Settings, logger, timeout_override: Optional[float] = None) -> str:
    client = SimpleHttpClient(settings=settings, logger=logger)
    try:
        resp = client.get(url, timeout_override=timeout_override)
        return resp.text
    except requests.RequestException as exc:
        logger.error(f"HTTP error al solicitar {url}: {exc}")
        raise


