from __future__ import annotations

import io
import csv
import json
import time
from typing import Iterable, List, Tuple

import streamlit as st

from app.services.scraping_service import ScrapingService
from app.services.site_registry import get_registered_sites
from infrastructure.config.settings import Settings
from infrastructure.logging.logger import get_logger


st.set_page_config(page_title="Scraper Libros", layout="wide")
st.title("Scraper de Libros – Multisitio")


def _product_to_row(p) -> dict:
    return {
        "title": p.title,
        "author": p.author or "",
        "price": int(p.price) if str(p.price).isdigit() or str(p.price).replace(".", "").isdigit() else str(p.price),
        "currency": p.currency,
        "availability": p.availability or "",
        "url": p.url,
        "source": p.source,
        "isbn": p.isbn or "",
        "created_at": p.created_at.isoformat(),
    }


@st.cache_data(ttl=600, show_spinner=False)
def fetch_cached(query: str | None, sites: Tuple[str, ...], limit: int) -> Tuple[List[dict], List[dict]]:
    settings = Settings()
    logger = get_logger()
    service = ScrapingService(settings=settings, logger=logger)

    all_rows: List[dict] = []
    timings: List[dict] = []
    for site_key in sites:
        start = time.time()
        try:
            items = service.scrape_many(site_keys=[site_key], query=query, limit=limit)
            duration = time.time() - start
            all_rows.extend(_product_to_row(p) for p in items)
            timings.append({"site": site_key, "items": len(items), "seconds": round(duration, 2)})
        except Exception as exc:  # noqa: BLE001 - mostramos en UI más abajo
            duration = time.time() - start
            timings.append({"site": site_key, "items": 0, "seconds": round(duration, 2), "error": str(exc)})
    return all_rows, timings


if "cancel" not in st.session_state:
    st.session_state.cancel = False

with st.sidebar:
    st.header("Opciones")
    sites = list(get_registered_sites().keys())
    selected = st.multiselect("Sitios", options=sites, default=sites[:1])
    query = st.text_input("Búsqueda", value="")
    limit = st.number_input("Límite", value=50, min_value=1, step=1)
    cols = st.columns(2)
    with cols[0]:
        run_btn = st.button("Buscar")
    with cols[1]:
        cancel_btn = st.button("Cancelar")

if cancel_btn:
    st.session_state.cancel = True
    st.warning("Ejecución cancelada por el usuario.")

results_rows: List[dict] = []
timings_rows: List[dict] = []

if run_btn and not st.session_state.cancel:
    with st.spinner("Ejecutando scraping..."):
        results_rows, timings_rows = fetch_cached(query=(query or None), sites=tuple(selected), limit=int(limit))

    # Feedback por sitio
    if timings_rows:
        st.subheader("Tiempos por sitio")
        st.dataframe(timings_rows, use_container_width=True)

    # Mostrar errores por sitio (si los hubo)
    for t in timings_rows:
        if "error" in t and t["error"]:
            st.error(f"{t['site']}: {t['error']}")

    # Tabla de resultados
    if results_rows:
        st.subheader("Resultados")
        st.dataframe(results_rows, use_container_width=True)

        # Descargas
        csv_buf = io.StringIO()
        writer = csv.DictWriter(csv_buf, fieldnames=list(results_rows[0].keys()))
        writer.writeheader()
        writer.writerows(results_rows)
        csv_bytes = csv_buf.getvalue().encode("utf-8")
        json_bytes = json.dumps(results_rows, ensure_ascii=False, indent=2).encode("utf-8")

        dcols = st.columns(2)
        with dcols[0]:
            st.download_button(
                label="Descargar CSV",
                data=csv_bytes,
                file_name="resultados.csv",
                mime="text/csv",
            )
        with dcols[1]:
            st.download_button(
                label="Descargar JSON",
                data=json_bytes,
                file_name="resultados.json",
                mime="application/json",
            )
    else:
        st.info("Sin resultados para los parámetros elegidos.")

# Reset de cancelación si el usuario modifica inputs y vuelve a ejecutar
if run_btn and st.session_state.cancel:
    st.session_state.cancel = False


