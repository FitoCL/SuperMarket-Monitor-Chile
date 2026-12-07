"""
Esquemas Pydantic normalizados, constantes de tiendas y parser de precio por unidad (kg/L/un).
"""

from __future__ import annotations

import asyncio
import math
import re
from typing import Dict, Optional
import httpx
from pydantic import BaseModel, Field

RETRY_STATUS_CODES = {429, 502, 503, 504}


async def fetch_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    headers: Dict[str, str],
    timeout: float = 10.0,
    follow_redirects: bool = True,
    max_retries: int = 2,
) -> httpx.Response:
    """Ejecuta GET asíncrono con reintentos y backoff exponencial ante 429/5xx o errores de red."""
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            resp = await client.get(
                url,
                headers=headers,
                timeout=timeout,
                follow_redirects=follow_redirects,
            )
            if resp.status_code not in RETRY_STATUS_CODES or attempt == max_retries:
                return resp
        except httpx.TransportError as exc:
            last_exc = exc
            if attempt == max_retries:
                raise
        await asyncio.sleep(0.4 * (2 ** attempt))
    if last_exc:
        raise last_exc
    raise RuntimeError("Error inesperado en fetch_with_retry")

HEADERS_BASE: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-CL,es;q=0.9",
}

TIENDAS_META: Dict[str, Dict[str, str]] = {
    "unimarc": {
        "id": "unimarc",
        "nombre": "Unimarc",
        "color": "#ef4444",
        "programa": "Club Unimarc",
        "plataforma": "VTEX + BFF Next.js",
    },
    "tottus": {
        "id": "tottus",
        "nombre": "Tottus",
        "color": "#84cc16",
        "programa": "Precio CMR",
        "plataforma": "Falabella Next.js SSR",
    },
    "jumbo": {
        "id": "jumbo",
        "nombre": "Jumbo",
        "color": "#22c55e",
        "programa": "Jumbo Prime",
        "plataforma": "Cencosud + Constructor.io",
    },
    "lider": {
        "id": "lider",
        "nombre": "Lider",
        "color": "#3b82f6",
        "programa": "Mi Club Lider",
        "plataforma": "Walmart Glass + GraphQL",
    },
    "acuenta": {
        "id": "acuenta",
        "nombre": "aCuenta",
        "color": "#f97316",
        "programa": "Precio Bodega",
        "plataforma": "Walmart Chile BFF",
    },
}


class ProductoNormalizado(BaseModel):
    tienda: str
    tienda_nombre: str = ""
    sku: str
    nombre: str
    marca: str = ""
    categoria: str = "Despensa"
    precio_normal: int = Field(..., ge=0)
    precio_oferta: Optional[int] = Field(default=None, ge=0)
    precio_efectivo: int = Field(..., gt=0)
    descuento_pct: int = Field(default=0, ge=0, le=99)
    precio_unidad: Optional[str] = None
    precio_unidad_valor: Optional[float] = None
    imagen_url: Optional[str] = None
    url: Optional[str] = None
    origen: str = "live"  # 'live' | 'catalogo'
    etiqueta_oferta: Optional[str] = None
    es_mas_barato: bool = False
    item_key: Optional[str] = None


_UNIT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|kilo|kilos|g|gr|grs|gramos|l|lt|lts|litro|litros|ml|cc|un|u|unid|unidades|rollos|rollo)\b",
    re.IGNORECASE,
)


def normalizar_precio_int(valor: object) -> int:
    """Convierte valores numéricos o strings chilenos ('$1.990') a entero CLP seguro."""
    if valor is None:
        return 0
    if isinstance(valor, (int, float)):
        if not math.isfinite(float(valor)):
            return 0
        return max(0, int(round(float(valor))))
    texto = str(valor).strip()
    limpio = re.sub(r"[^\d]", "", texto)
    if not limpio:
        return 0
    return int(limpio)


def calcular_precio_unidad(nombre: str, precio_efectivo: int) -> tuple[Optional[str], Optional[float]]:
    """
    Calcula precio normalizado por kg, L o unidad a partir del nombre del producto.
    Ej: 'Aceite Maravilla 900 ml' a $1.890 -> ('$2.100 / L', 2100.0)
    """
    if precio_efectivo <= 0 or not nombre:
        return None, None
    match = _UNIT_RE.search(nombre)
    if not match:
        return None, None

    qty_str = match.group(1).replace(",", ".")
    unit = match.group(2).lower()
    try:
        qty = float(qty_str)
    except ValueError:
        return None, None

    if qty <= 0 or not math.isfinite(qty):
        return None, None

    if unit in ("kg", "kilo", "kilos"):
        val = precio_efectivo / qty
        return f"${int(round(val)):,}".replace(",", ".") + " / kg", round(val, 2)
    if unit in ("g", "gr", "grs", "gramos"):
        kg = qty / 1000.0
        val = precio_efectivo / kg
        return f"${int(round(val)):,}".replace(",", ".") + " / kg", round(val, 2)
    if unit in ("l", "lt", "lts", "litro", "litros"):
        val = precio_efectivo / qty
        return f"${int(round(val)):,}".replace(",", ".") + " / L", round(val, 2)
    if unit in ("ml", "cc"):
        litros = qty / 1000.0
        val = precio_efectivo / litros
        return f"${int(round(val)):,}".replace(",", ".") + " / L", round(val, 2)
    if unit in ("un", "u", "unid", "unidades", "rollo", "rollos"):
        val = precio_efectivo / qty
        label = "rollo" if "rollo" in unit else "un"
        return f"${int(round(val)):,}".replace(",", ".") + f" / {label}", round(val, 2)
    return None, None


def construir_producto(
    *,
    tienda: str,
    sku: str,
    nombre: str,
    marca: str = "",
    categoria: str = "Despensa",
    precio_normal: int,
    precio_oferta: Optional[int] = None,
    precio_unidad: Optional[str] = None,
    imagen_url: Optional[str] = None,
    url: Optional[str] = None,
    origen: str = "live",
    etiqueta_oferta: Optional[str] = None,
    item_key: Optional[str] = None,
) -> Optional[ProductoNormalizado]:
    p_norm = normalizar_precio_int(precio_normal)
    p_ofer = normalizar_precio_int(precio_oferta) if precio_oferta is not None else 0
    p_efectivo = p_ofer if (0 < p_ofer < p_norm or p_norm == 0) else p_norm
    if p_efectivo <= 0:
        return None
    if p_norm <= 0:
        p_norm = p_efectivo

    desc_pct = 0
    oferta_real: Optional[int] = None
    if 0 < p_efectivo < p_norm:
        oferta_real = p_efectivo
        desc_pct = int(round(((p_norm - p_efectivo) / p_norm) * 100))

    p_unit_str, p_unit_val = calcular_precio_unidad(nombre, p_efectivo)
    if precio_unidad and not p_unit_str:
        p_unit_str = precio_unidad

    meta = TIENDAS_META.get(tienda, {})
    return ProductoNormalizado(
        tienda=tienda,
        tienda_nombre=meta.get("nombre", tienda.capitalize()),
        sku=str(sku),
        nombre=nombre.strip(),
        marca=marca.strip(),
        categoria=categoria,
        precio_normal=p_norm,
        precio_oferta=oferta_real,
        precio_efectivo=p_efectivo,
        descuento_pct=desc_pct,
        precio_unidad=p_unit_str,
        precio_unidad_valor=p_unit_val,
        imagen_url=imagen_url,
        url=url,
        origen=origen,
        etiqueta_oferta=etiqueta_oferta or (meta.get("programa") if oferta_real else None),
        item_key=item_key,
    )
