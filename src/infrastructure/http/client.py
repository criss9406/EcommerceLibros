from __future__ import annotations

import time
from typing import Dict, Optional
from urllib.parse import urlparse

import requests

from infrastructure.config.settings import Settings


def build_session(user_agent: str | None = None) -> requests.Session:
    session = requests.Session()
    headers = {}
    if user_agent:
        headers["User-Agent"] = user_agent
    session.headers.update(headers)
    return session


class SimpleHttpClient:
    def __init__(self, settings: Settings, logger) -> None:
        self.settings = settings
        self.logger = logger
        self.session = build_session(user_agent=settings.http.user_agent)
        self._robots_cache: Dict[str, list[str]] = {}
        self._last_request_at: float = 0.0

    def _effective_timeout(self, netloc: str) -> float:
        # Timeout por sitio si existe; si no, global
        if netloc.endswith("feriachilenadellibro.cl"):
            per_site = self.settings.sites.feriachilena.timeout_sec
            if per_site is not None:
                return float(per_site)
        return float(self.settings.http.timeout_sec)

    def _effective_sleep(self, netloc: str) -> float:
        if netloc.endswith("feriachilenadellibro.cl"):
            per_site = self.settings.sites.feriachilena.rate_limit_sleep_sec
            if per_site is not None:
                return float(per_site)
        return float(self.settings.http.rate_limit_sleep_sec)

    def _rate_limit(self, netloc: str) -> None:
        sleep_sec = self._effective_sleep(netloc)
        now = time.time()
        elapsed = now - self._last_request_at
        if elapsed < sleep_sec:
            time.sleep(max(0.0, sleep_sec - elapsed))
        self._last_request_at = time.time()

    def _fetch_robots(self, netloc: str) -> list[str]:
        url = f"https://{netloc}/robots.txt"
        try:
            resp = self.session.get(url, timeout=5)
            if resp.status_code == 200:
                lines = [ln.strip() for ln in resp.text.splitlines()]
                return lines
        except requests.RequestException:
            return []
        return []

    def _is_allowed_by_robots(self, url: str) -> bool:
        if not self.settings.http.respect_robots_txt:
            return True
        parsed = urlparse(url)
        netloc = parsed.netloc
        rules = self._robots_cache.get(netloc)
        if rules is None:
            rules = self._fetch_robots(netloc)
            self._robots_cache[netloc] = rules
        # Parser muy simple: si hay Disallow: / y User-agent: * aplicable
        ua_all = False
        disallows: list[str] = []
        for i, line in enumerate(rules):
            if line.lower().startswith("user-agent:"):
                ua_all = (line.split(":", 1)[1].strip() in ("*", "ScraperBot/1.0"))
            if ua_all and line.lower().startswith("disallow:"):
                path = line.split(":", 1)[1].strip()
                if path:
                    disallows.append(path)
            if line == "":
                ua_all = False
        path = parsed.path or "/"
        for rule in disallows:
            if path.startswith(rule):
                return False
        return True

    def get(self, url: str, timeout_override: Optional[float] = None) -> requests.Response:
        parsed = urlparse(url)
        netloc = parsed.netloc
        if not self._is_allowed_by_robots(url):
            raise requests.HTTPError(f"robots.txt prohíbe acceder a {url}")

        max_retries = max(0, int(self.settings.http.max_retries))
        backoff_base = float(self.settings.http.backoff_base_sec)
        timeout = float(timeout_override or self._effective_timeout(netloc))

        attempt = 0
        while True:
            self._rate_limit(netloc)
            try:
                resp = self.session.get(url, timeout=timeout)
                if resp.status_code >= 500 or resp.status_code == 429:
                    if attempt < max_retries:
                        delay = backoff_base * (2 ** attempt)
                        self.logger.warning(f"HTTP {resp.status_code} en {url}. Reintentando en {delay:.1f}s (intento {attempt+1}/{max_retries})")
                        time.sleep(delay)
                        attempt += 1
                        continue
                resp.raise_for_status()
                return resp
            except requests.RequestException as exc:
                if attempt < max_retries:
                    delay = backoff_base * (2 ** attempt)
                    self.logger.warning(f"Error {exc.__class__.__name__} al solicitar {url}. Reintento en {delay:.1f}s (intento {attempt+1}/{max_retries})")
                    time.sleep(delay)
                    attempt += 1
                    continue
                raise


