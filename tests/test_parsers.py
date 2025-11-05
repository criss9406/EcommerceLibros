from __future__ import annotations

from decimal import Decimal
from datetime import datetime

from src.infrastructure.parsing.feriachilena_parser import parse_product_list


HTML_FIXTURE = """
<!doctype html>
<html>
  <head><meta charset="utf-8"><title>Fixture</title></head>
  <body>
    <ul class="products">
      <li class="product">
        <a href="/producto/libro-a/"><h2 class="woocommerce-loop-product__title">Libro A</h2></a>
        <span class="price"><ins><span class="woocommerce-Price-amount amount"><bdi>$ 12.990</bdi></span></ins></span>
        <span class="stock">Disponible</span>
      </li>
      <li class="product">
        <a href="/producto/libro-b/"><h2 class="woocommerce-loop-product__title">Libro B</h2></a>
        <span class="price"><span class="woocommerce-Price-amount amount"><bdi>$ 9.990</bdi></span></span>
        <span class="out-of-stock">Agotado</span>
      </li>
    </ul>
  </body>
</html>
"""


def test_parse_product_list_basic():
    items = parse_product_list(HTML_FIXTURE, source="feriachilena", limit=10)
    assert isinstance(items, list)
    assert len(items) >= 2

    first = items[0]
    assert first.title == "Libro A"
    assert first.currency == "CLP"
    assert isinstance(first.price, Decimal)
    assert first.price == Decimal("12990")
    assert first.url.startswith("https://feriachilenadellibro.cl/")
    assert isinstance(first.created_at, datetime)
    assert first.created_at.tzinfo is not None  # fecha en UTC con tz


def test_parse_product_list_availability():
    items = parse_product_list(HTML_FIXTURE, source="feriachilena", limit=10)
    titles_to_availability = {it.title: (it.availability or "").lower() for it in items}
    assert "disponible" in titles_to_availability.get("Libro A", "")
    assert "agotado" in titles_to_availability.get("Libro B", "")


if __name__ == "__main__":
    # Ejecución manual de tests sin framework
    test_parse_product_list_basic()
    test_parse_product_list_availability()
    print("OK: tests parsers básicos pasaron")


