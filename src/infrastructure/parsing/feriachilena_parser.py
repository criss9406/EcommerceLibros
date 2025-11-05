from __future__ import annotations

from decimal import Decimal
from typing import List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from domain.models import Product


BASE_ORIGIN = "https://feriachilenadellibro.cl/"


def parse_product_list(html: str, source: str, limit: int = 50) -> List[Product]:
    """Parser real basado en WooCommerce para Feria Chilena del Libro.

    - Contenedor de productos: `.products .product`
    - Título: `h2.woocommerce-loop-product__title`
    - Precio actual: `ins .woocommerce-Price-amount, ins bdi` o fallback `.price .woocommerce-Price-amount, .price bdi, .woocommerce-Price-amount`
    - URL: primer `a` dentro de la tarjeta
    - Disponibilidad: `.out-of-stock` o `.stock` si existe
    - Moneda: fija `CLP`
    """
    soup = BeautifulSoup(html, "html.parser")
    items: List[Product] = []

    cards = soup.select(".products .product")
    for card in cards:
        # Título
        title_el = card.select_one("h2.woocommerce-loop-product__title")
        title = title_el.get_text(strip=True) if title_el else ""

        # URL absoluta
        link_el = card.select_one("a")
        href = link_el.get("href") if link_el else ""
        url = urljoin(BASE_ORIGIN, href) if href else ""

        # Precio (considera descuentos con <ins>/<del>)
        current_el = card.select_one("ins .woocommerce-Price-amount, ins bdi")
        if current_el is None:
            current_el = card.select_one(".price .woocommerce-Price-amount, .price bdi, .woocommerce-Price-amount")
        original_el = card.select_one("del .woocommerce-Price-amount, del bdi")

        price_text = current_el.get_text(strip=True) if current_el else (original_el.get_text(strip=True) if original_el else "0")
        price = _parse_price_clp(price_text)

        # Disponibilidad (WooCommerce usa .out-of-stock / .stock)
        availability_el = card.select_one(".out-of-stock, .stock")
        availability = availability_el.get_text(strip=True) if availability_el else None

        items.append(Product(
            title=title,
            author=None,              # No disponible en listado
            price=price,
            currency="CLP",
            availability=availability,
            url=url,
            source=source,
            isbn=None,                # No disponible en listado
            created_at=Product.now_utc(),
        ))
        if len(items) >= limit:
            break

    return items


def _parse_price_clp(text: str) -> Decimal:
    # Limpieza similar al script original: quita $, espacios, NBSP, puntos miles; coma -> punto
    cleaned = (
        text.replace("$", "")
            .replace(" ", "")
            .replace("\u00a0", "")
            .replace(".", "")
            .replace(",", ".")
            .strip()
    )
    try:
        return Decimal(cleaned)
    except Exception:
        digits = "".join(ch for ch in cleaned if (ch.isdigit() or ch == "."))
        return Decimal(digits or "0")


