"""
SuperMarket-Monitor — API Unificada y Monitor Inteligente de Precios de Supermercados (Chile)
Stack: FastAPI + Uvicorn (ASGI) + SQLite WAL + Vanilla JS (Obsidian Market HUD)
"""

from __future__ import annotations

import asyncio
import hmac
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

import history_db
import product_art
import supermarket_service

BASE_DIR = Path(__file__).resolve().parent
CSRF_FILE = history_db.DATA_DIR / ".csrf_token"
MAX_BODY_BYTES = 128 * 1024  # 128 KB


def _load_or_create_csrf_token() -> str:
    history_db.ensure_data_dir()
    if CSRF_FILE.exists():
        tok = CSRF_FILE.read_text(encoding="utf-8").strip()
        if len(tok) >= 32:
            return tok
    tok = secrets.token_urlsafe(32)
    CSRF_FILE.write_text(tok, encoding="utf-8")
    return tok


CSRF_TOKEN = _load_or_create_csrf_token()
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "").strip()
SYNC_INTERVAL_SECONDS = int(os.environ.get("SYNC_INTERVAL_SECONDS", "1800"))


async def _background_price_sync_loop() -> None:
    """Actualiza periódicamente los precios de los ítems en seguimiento sin bloquear el servidor."""
    while True:
        await asyncio.sleep(max(60, SYNC_INTERVAL_SECONDS))
        try:
            items = history_db.listar_canasta()
            for item in items[:8]:
                await supermarket_service.buscar_unificado(
                    query=item["query_busqueda"],
                    guardar=True,
                )
        except asyncio.CancelledError:
            break
        except Exception:
            pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    history_db.init_db()
    supermarket_service.sembrar_historial_inicial_si_vacio()
    sync_task = asyncio.create_task(_background_price_sync_loop())
    try:
        yield
    finally:
        sync_task.cancel()
        try:
            await sync_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="SuperMarket-Monitor — Radar de Precios & Canasta Inteligente",
    version="1.0.0",
    lifespan=lifespan,
)


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Límite de tamaño de payload
        cl = request.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "Payload demasiado grande"}, status_code=413)

        # Validación CSRF + Origin para métodos mutantes
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            origin = request.headers.get("origin") or request.headers.get("referer")
            if origin:
                parsed = urlparse(origin)
                if parsed.hostname not in ("127.0.0.1", "localhost"):
                    return JSONResponse({"detail": "Origin no permitido"}, status_code=403)
            sent_token = request.headers.get("x-csrf-token", "")
            if not sent_token or not hmac.compare_digest(sent_token, CSRF_TOKEN):
                return JSONResponse({"detail": "Token CSRF inválido o ausente"}, status_code=403)

        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data: https:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'"
        )
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


app.add_middleware(SecurityMiddleware)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# --- Modelos Pydantic ---

class CanastaAddRequest(BaseModel):
    item_key: str = Field(..., min_length=2, max_length=120)
    nombre: str = Field(..., min_length=2, max_length=200)
    query_busqueda: str = Field(..., min_length=2, max_length=200)
    categoria: str = Field(default="Despensa", max_length=80)
    cantidad: int = Field(default=1, ge=1, le=99)
    imagen_url: Optional[str] = Field(default=None, max_length=500)
    unidad_referencia: Optional[str] = Field(default=None, max_length=60)


class CanastaQtyRequest(BaseModel):
    cantidad: int = Field(..., ge=0, le=99)


class PresupuestoRequest(BaseModel):
    presupuesto_objetivo: int = Field(..., ge=1000, le=5000000)


class ConfigUpdateRequest(BaseModel):
    comuna: Optional[str] = Field(default=None, max_length=80)
    modo_busqueda: Optional[str] = Field(default=None, pattern="^(hibrido|live)$")
    jumbo_api_key: Optional[str] = Field(default=None, max_length=300)
    lider_cookie: Optional[str] = Field(default=None, max_length=4000)
    acuenta_cookie: Optional[str] = Field(default=None, max_length=4000)
    unimarc_cookie: Optional[str] = Field(default=None, max_length=4000)
    tottus_cookie: Optional[str] = Field(default=None, max_length=4000)


# --- Rutas UI ---

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"csrf_token": CSRF_TOKEN},
    )


# --- Rutas Arte SVG de Productos ---

@app.get("/api/v1/art/{slug}")
async def obtener_arte_producto(slug: str):
    svg = product_art.render_product_svg(slug)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )


# --- Rutas API REST ---

@app.get("/api/health")
async def health():
    cfg = history_db.load_adapters_config()
    ultimo_sync = history_db.obtener_ultimo_sync()
    return {
        "status": "ok",
        "app": "SuperMarket-Monitor",
        "fecha_cl": history_db.format_chile_ts(),
        "comuna": cfg.get("comuna", "Santiago"),
        "modo_busqueda": cfg.get("modo_busqueda", "hibrido"),
        "keys_configuradas": {
            "jumbo": bool(cfg.get("jumbo_api_key")),
            "lider": bool(cfg.get("lider_cookie")),
            "acuenta": bool(cfg.get("acuenta_cookie")),
            "unimarc": True,
            "tottus": True,
        },
        "ultimo_sync": ultimo_sync,
    }


@app.get("/api/v1/vitrinas")
async def vitrinas():
    return supermarket_service.obtener_vitrinas_destacadas()


@app.get("/api/v1/buscar")
async def buscar(
    q: str = Query(default="", max_length=120, description="Producto a buscar"),
    categoria: str = Query(default="", max_length=60),
    solo_ofertas: bool = Query(default=False),
    guardar: bool = Query(default=True),
):
    return await supermarket_service.buscar_unificado(
        query=q,
        categoria=categoria,
        solo_ofertas=solo_ofertas,
        guardar=guardar,
    )


@app.get("/api/v1/historial")
async def historial(
    tienda: Optional[str] = Query(default=None, max_length=40),
    sku: Optional[str] = Query(default=None, max_length=80),
    nombre: Optional[str] = Query(default=None, max_length=120),
):
    if not tienda and not sku and not nombre:
        raise HTTPException(status_code=400, detail="Debes indicar tienda/sku o nombre")
    series = history_db.obtener_historial_producto(
        tienda=tienda,
        sku=sku,
        nombre_like=nombre,
        limit=150,
    )
    return {"total": len(series), "series": series}


@app.get("/api/v1/canasta")
async def ver_canasta():
    return supermarket_service.calcular_optimizacion_canasta()


@app.post("/api/v1/canasta/items")
async def agregar_a_canasta(payload: CanastaAddRequest):
    history_db.agregar_o_actualizar_item_canasta(
        item_key=payload.item_key,
        nombre=payload.nombre,
        query_busqueda=payload.query_busqueda,
        categoria=payload.categoria,
        cantidad=payload.cantidad,
        imagen_url=payload.imagen_url,
        unidad_referencia=payload.unidad_referencia,
        sumar_si_existe=True,
    )
    return supermarket_service.calcular_optimizacion_canasta()


@app.put("/api/v1/canasta/items/{item_id}")
async def actualizar_item_canasta(item_id: int, payload: CanastaQtyRequest):
    history_db.actualizar_cantidad_canasta(item_id, payload.cantidad)
    return supermarket_service.calcular_optimizacion_canasta()


@app.delete("/api/v1/canasta/items/{item_id}")
async def quitar_item_canasta(item_id: int):
    history_db.eliminar_item_canasta(item_id)
    return supermarket_service.calcular_optimizacion_canasta()


@app.post("/api/v1/canasta/limpiar")
async def vaciar_canasta():
    history_db.limpiar_canasta()
    return supermarket_service.calcular_optimizacion_canasta()


@app.post("/api/v1/canasta/sugerida/{canasta_id}")
async def cargar_canasta_sugerida(canasta_id: str, reemplazar: bool = Query(default=True)):
    try:
        return supermarket_service.aplicar_canasta_sugerida(canasta_id, reemplazar=reemplazar)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/v1/canasta/presupuesto")
async def guardar_presupuesto(payload: PresupuestoRequest):
    history_db.set_preferencia("presupuesto_objetivo", str(payload.presupuesto_objetivo))
    return supermarket_service.calcular_optimizacion_canasta()


@app.get("/api/v1/canasta/exportar")
async def exportar_canasta_excel():
    xlsx_bytes = supermarket_service.generar_excel_canasta()
    return StreamingResponse(
        iter([xlsx_bytes]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="canasta_supermercados_cl.xlsx"'},
    )


@app.get("/api/v1/config")
async def obtener_config():
    cfg = history_db.load_adapters_config()
    return {
        "comuna": cfg.get("comuna", "Santiago"),
        "modo_busqueda": cfg.get("modo_busqueda", "hibrido"),
        "jumbo_api_key_set": bool(cfg.get("jumbo_api_key")),
        "lider_cookie_set": bool(cfg.get("lider_cookie")),
        "acuenta_cookie_set": bool(cfg.get("acuenta_cookie")),
        "unimarc_cookie_set": bool(cfg.get("unimarc_cookie")),
        "tottus_cookie_set": bool(cfg.get("tottus_cookie")),
    }


@app.post("/api/v1/config")
async def actualizar_config(request: Request, payload: ConfigUpdateRequest):
    if ADMIN_TOKEN:
        sent_admin = request.headers.get("x-admin-token", "")
        if not sent_admin or not hmac.compare_digest(sent_admin, ADMIN_TOKEN):
            raise HTTPException(status_code=403, detail="Admin Token inválido o ausente")
    updates: Dict[str, Any] = {}
    for k, v in payload.model_dump().items():
        if v is not None:
            updates[k] = v
    cfg = history_db.save_adapters_config(updates)
    if payload.comuna:
        history_db.set_preferencia("comuna", payload.comuna)
    return {
        "ok": True,
        "comuna": cfg.get("comuna"),
        "modo_busqueda": cfg.get("modo_busqueda"),
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8085"))
    uvicorn.run("app:app", host="127.0.0.1", port=port, workers=1, reload=False)
