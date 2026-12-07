"""Adaptador Unimarc (VTEX / BFF Next.js)."""

from __future__ import annotations

from typing import Any, Dict, List
from urllib.parse import quote
import httpx

from adapters.base import HEADERS_BASE, ProductoNormalizado, construir_producto, fetch_with_retry


async def buscar_unimarc(
    client: httpx.AsyncClient,
    query: str,
    cookie: str = "",
) -> tuple[List[ProductoNormalizado], Dict[str, Any]]:
    url = f"https://www.unimarc.cl/api/catalog_system/pub/products/search/{quote(query)}?_from=0&_to=11"
    headers = dict(HEADERS_BASE)
    if cookie:
        headers["Cookie"] = cookie

    resultados: List[ProductoNormalizado] = []
    status: Dict[str, Any] = {"tienda": "unimarc", "ok": False, "origen": "live", "detalle": ""}
    try:
        resp = await fetch_with_retry(client, url, headers=headers, timeout=9.0, follow_redirects=True)
        if resp.status_code in (200, 206):
            data = resp.json()
            if isinstance(data, list):
                for item in data:
                    items = item.get("items") or []
                    if not items:
                        continue
                    sku_data = items[0]
                    sellers = sku_data.get("sellers") or []
                    offer = sellers[0].get("commertialOffer", {}) if sellers else {}
                    p_normal = offer.get("ListPrice") or offer.get("PriceWithoutDiscount") or 0
                    p_oferta = offer.get("Price") or 0
                    images = sku_data.get("images") or []
                    img_url = images[0].get("imageUrl") if images else None
                    cats = item.get("categories") or []
                    cat = cats[0].strip("/").split("/")[0] if cats else "Despensa"
                    link = item.get("linkText", "")
                    prod = construir_producto(
                        tienda="unimarc",
                        sku=str(item.get("productId") or sku_data.get("itemId") or ""),
                        nombre=item.get("productName") or item.get("productTitle") or "",
                        marca=item.get("brand") or "",
                        categoria=cat,
                        precio_normal=p_normal or p_oferta,
                        precio_oferta=p_oferta if p_oferta and p_oferta < (p_normal or p_oferta) else None,
                        imagen_url=img_url,
                        url=f"https://www.unimarc.cl/{link}/p" if link else "https://www.unimarc.cl",
                        origen="live",
                    )
                    if prod:
                        resultados.append(prod)
                status["ok"] = True
                status["detalle"] = f"{len(resultados)} productos en vivo"
        else:
            status["origen"] = "catalogo"
            status["detalle"] = "Usando catálogo de referencia"
    except Exception as exc:
        status["detalle"] = str(exc)[:120]
    return resultados, status
