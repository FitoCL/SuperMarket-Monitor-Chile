"""Adaptador Tottus (Falabella Next.js SSR __NEXT_DATA__)."""

from __future__ import annotations

import json
from typing import Any, Dict, List
from urllib.parse import quote
from bs4 import BeautifulSoup
import httpx

from adapters.base import HEADERS_BASE, ProductoNormalizado, construir_producto, fetch_with_retry, normalizar_precio_int


async def buscar_tottus(
    client: httpx.AsyncClient,
    query: str,
    cookie: str = "",
) -> tuple[List[ProductoNormalizado], Dict[str, Any]]:
    url = f"https://www.tottus.cl/tottus-cl/buscar?Ntt={quote(query)}"
    headers = dict(HEADERS_BASE)
    if cookie:
        headers["Cookie"] = cookie

    resultados: List[ProductoNormalizado] = []
    status: Dict[str, Any] = {"tienda": "tottus", "ok": False, "origen": "live", "detalle": ""}
    try:
        resp = await fetch_with_retry(client, url, headers=headers, timeout=11.0, follow_redirects=True)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            script = soup.find("script", id="__NEXT_DATA__")
            if script and script.string:
                data = json.loads(script.string)
                page_props = data.get("props", {}).get("pageProps", {})
                productos = page_props.get("results") or page_props.get("searchData", {}).get("results") or []
                for p in productos[:12]:
                    precios = p.get("prices") or []
                    p_normal = 0
                    p_oferta = None
                    etiqueta = None
                    for pr in precios:
                        val_list = pr.get("price") or []
                        val = normalizar_precio_int(val_list[0]) if val_list else 0
                        tipo = str(pr.get("type", "")).lower()
                        if "cmr" in tipo or "event" in tipo or pr.get("crossed") is False:
                            if val > 0 and (p_oferta is None or val < p_oferta):
                                p_oferta = val
                                if "cmr" in tipo:
                                    etiqueta = "Precio CMR"
                        if val > p_normal:
                            p_normal = val

                    if p_normal == 0 and p_oferta:
                        p_normal = p_oferta
                    media = p.get("mediaUrls") or p.get("images") or []
                    img_url = media[0] if media and isinstance(media[0], str) else None
                    if not img_url and isinstance(p.get("media"), dict):
                        img_url = p["media"].get("image")

                    prod_url = p.get("url") or ""
                    if prod_url and prod_url.startswith("/"):
                        prod_url = f"https://www.tottus.cl{prod_url}"

                    prod = construir_producto(
                        tienda="tottus",
                        sku=str(p.get("skuId") or p.get("productId") or ""),
                        nombre=p.get("displayName") or p.get("name") or "",
                        marca=p.get("brand") or "",
                        categoria="Despensa",
                        precio_normal=p_normal,
                        precio_oferta=p_oferta if p_oferta and p_oferta < p_normal else None,
                        imagen_url=img_url,
                        url=prod_url or "https://www.tottus.cl",
                        origen="live",
                        etiqueta_oferta=etiqueta,
                    )
                    if prod:
                        resultados.append(prod)
                status["ok"] = True
                status["detalle"] = f"{len(resultados)} productos en vivo"
            else:
                status["detalle"] = "Sin __NEXT_DATA__ en respuesta"
        else:
            status["detalle"] = f"HTTP {resp.status_code}"
    except Exception as exc:
        status["detalle"] = str(exc)[:120]
    return resultados, status
