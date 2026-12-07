"""Adaptador Super Bodega aCuenta (Walmart Chile BFF + cookies opcionales)."""

from __future__ import annotations

import json
from typing import Any, Dict, List
from urllib.parse import quote
from bs4 import BeautifulSoup
import httpx

from adapters.base import HEADERS_BASE, ProductoNormalizado, construir_producto, fetch_with_retry


async def buscar_acuenta(
    client: httpx.AsyncClient,
    query: str,
    cookie: str = "",
) -> tuple[List[ProductoNormalizado], Dict[str, Any]]:
    resultados: List[ProductoNormalizado] = []
    status: Dict[str, Any] = {"tienda": "acuenta", "ok": False, "origen": "live", "detalle": ""}

    if not cookie.strip():
        status["origen"] = "catalogo"
        status["detalle"] = "Usando catálogo de referencia"
        return resultados, status

    url = f"https://www.acuenta.cl/search?name={quote(query)}"
    headers = dict(HEADERS_BASE)
    headers["Cookie"] = cookie.strip()

    try:
        resp = await fetch_with_retry(client, url, headers=headers, timeout=11.0, follow_redirects=True)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            script = soup.find("script", id="__NEXT_DATA__")
            if script and script.string:
                data = json.loads(script.string)
                stacks = (
                    data.get("props", {})
                    .get("pageProps", {})
                    .get("initialData", {})
                    .get("searchResult", {})
                    .get("itemStacks", [])
                )
                items = stacks[0].get("items", []) if stacks else []
                for item in items[:12]:
                    price_info = item.get("priceInfo") or {}
                    p_actual = (price_info.get("currentPrice") or {}).get("price") or item.get("price") or 0
                    p_was = (price_info.get("wasPrice") or {}).get("price") or p_actual
                    img_info = item.get("imageInfo") or {}
                    prod_url = item.get("canonicalUrl") or ""
                    if prod_url.startswith("/"):
                        prod_url = f"https://www.acuenta.cl{prod_url}"
                    prod = construir_producto(
                        tienda="acuenta",
                        sku=str(item.get("usItemId") or item.get("id") or ""),
                        nombre=item.get("name") or "",
                        marca=item.get("brand") or "",
                        categoria="Despensa",
                        precio_normal=p_was or p_actual,
                        precio_oferta=p_actual if p_actual and p_actual < p_was else None,
                        imagen_url=img_info.get("thumbnailUrl"),
                        url=prod_url or "https://www.acuenta.cl",
                        origen="live",
                        etiqueta_oferta="Precio Bodega" if p_actual and p_actual < p_was else None,
                    )
                    if prod:
                        resultados.append(prod)
                status["ok"] = True
                status["detalle"] = f"{len(resultados)} productos en vivo"
            else:
                status["detalle"] = "Bloqueo anti-bot o __NEXT_DATA__ ausente"
        else:
            status["detalle"] = f"HTTP {resp.status_code} (WAF)"
    except Exception as exc:
        status["detalle"] = str(exc)[:120]
    return resultados, status
