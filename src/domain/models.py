from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional


@dataclass
class Product:
    title: str
    author: Optional[str]
    price: Decimal
    currency: str
    availability: Optional[str]
    url: str
    source: str
    isbn: Optional[str]
    created_at: datetime

    @staticmethod
    def now_utc() -> datetime:
        return datetime.now(timezone.utc)


