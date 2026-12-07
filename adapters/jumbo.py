"""Adaptador Jumbo (Cencosud + Constructor.io ac.cnstrc.com)."""

from __future__ import annotations

from typing import Any, Dict, List
from urllib.parse import quote
import httpx

from adapters.base import HEADERS_BASE, ProductoNormalizado, construir_producto, fetch_with_retry


async def buscar_jumbo(
    client: httpx.AsyncClient,
    query: str,
    api_key: str = "",
) -> tuple[List[ProductoNormalizado], Dict[str, Any]]:
    resultados: List[ProductoNormalizado] = []
    status: Dict[str, Any] = {"tienda": "jumbo", "ok": False, "origen": "live", "detalle": ""}

    key = (api_key or "").strip()
    if not key or key == "KEY_CAPTURADA_DESDE_JUMBO_CL":
        status["detalle"] = "Requiere Constructor API Key (configurable en Ajustes)"
        return resultados, status

    url = f"https://ac.cnstrc.com/search/{quote(query)}?key={quote(key)}&num_results_per_page=12"
    try:
        resp = await fetch_with_retry(client, url, headers=HEADERS_BASE, timeout=9.0)
        if resp.status_code == 200:
            items = resp.json().get("response", {}).get("results", [])
            for item in items:
                d = item.get("data", {})
                p_normal = d.get("list_price") or d.get("price") or 0
                p_oferta = d.get("offer_price") or d.get("prime_price") or d.get("price")
                rel_url = d.get("url") or ""
                full_url = f"https://www.jumbo.cl{rel_url}" if rel_url.startswith("/") else (rel_url or "https://www.jumbo.cl")
                prod = construir_producto(
                    tienda="jumbo",
                    sku=str(d.get("id") or d.get("sku") or ""),
                    nombre=item.get("value") or d.get("name") or "",
                    marca=d.get("brand") or "",
                    categoria=d.get("category") or "Despensa",
                    precio_normal=p_normal,
                    precio_oferta=p_oferta if p_oferta and p_oferta < p_normal else None,
                    imagen_url=d.get("image_url") or d.get("img"),
                    url=full_url,
                    origen="live",
                )
                if prod:
                    resultados.append(prod)
            status["ok"] = True
            status["detalle"] = f"{len(resultados)} productos en vivo"
        else:
            status["detalle"] = f"HTTP {resp.status_code}"
    except Exception as exc:
        status["detalle"] = str(exc)[:120]
    return resultados, status
