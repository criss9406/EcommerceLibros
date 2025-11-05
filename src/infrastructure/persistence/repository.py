from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable

from domain.models import Product


class Repository(ABC):
    @abstractmethod
    def save_items(self, items: Iterable[Product]) -> None:  # pragma: no cover - interfaz
        raise NotImplementedError


