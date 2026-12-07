"""
Módulo de persistencia en SQLite (modo WAL) para:
- Historial de precios por supermercado y SKU
- Canasta de seguimiento del usuario (items + cantidades + presupuesto)
- Configuración persistente de adaptadores (comuna, API keys, cookies opcionales)
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

CHILE_TZ = ZoneInfo("America/Santiago")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "precios_supermercados.db"
CONFIG_PATH = DATA_DIR / "adapters_config.json"

_DB_LOCK = threading.Lock()


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_data_dir()
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    """Inicializa el esquema SQLite en modo WAL e índices."""
    with _DB_LOCK:
        with get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS historial_precios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tienda TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    marca TEXT,
                    categoria TEXT,
                    precio_normal INTEGER NOT NULL,
                    precio_oferta INTEGER,
                    precio_efectivo INTEGER NOT NULL,
                    precio_unidad TEXT,
                    imagen_url TEXT,
                    url TEXT,
                    comuna TEXT DEFAULT 'Santiago',
                    origen TEXT DEFAULT 'live',
                    fecha_consulta TEXT NOT NULL
                );
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_historial_tienda_sku
                ON historial_precios(tienda, sku, fecha_consulta);
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_historial_fecha
                ON historial_precios(fecha_consulta);
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_historial_nombre
                ON historial_precios(nombre);
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS canasta_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_key TEXT NOT NULL UNIQUE,
                    nombre TEXT NOT NULL,
                    query_busqueda TEXT NOT NULL,
                    categoria TEXT DEFAULT 'Despensa',
                    cantidad INTEGER NOT NULL DEFAULT 1,
                    imagen_url TEXT,
                    unidad_referencia TEXT,
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS app_preferencias (
                    clave TEXT PRIMARY KEY,
                    valor TEXT NOT NULL
                );
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS sync_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha_sync TEXT NOT NULL,
                    comuna TEXT NOT NULL,
                    total_productos INTEGER NOT NULL,
                    tiendas_activas TEXT NOT NULL,
                    estado TEXT NOT NULL
                );
            """)

            # Preferencias por defecto si no existen
            conn.execute("""
                INSERT OR IGNORE INTO app_preferencias (clave, valor)
                VALUES ('presupuesto_objetivo', '45000'), ('comuna', 'Santiago');
            """)
            conn.commit()


def format_chile_ts(iso_str: Optional[str] = None) -> str:
    """Convierte ISO UTC/aware a DD/MM/YYYY HH:MM:SS (America/Santiago)."""
    if not iso_str:
        dt = datetime.now(CHILE_TZ)
    else:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(CHILE_TZ)
    return dt.strftime("%d/%m/%Y %H:%M:%S")


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def guardar_snapshots_precios(productos: List[Dict[str, Any]], comuna: str = "Santiago") -> int:
    """Guarda instantáneas de precios en historial_precios."""
    if not productos:
        return 0
    ahora = now_utc_iso()
    rows = [
        (
            p["tienda"],
            p["sku"],
            p["nombre"],
            p.get("marca") or "",
            p.get("categoria") or "General",
            int(p["precio_normal"]),
            int(p["precio_oferta"]) if p.get("precio_oferta") is not None else None,
            int(p["precio_efectivo"]),
            p.get("precio_unidad"),
            p.get("imagen_url"),
            p.get("url"),
            comuna,
            p.get("origen", "live"),
            ahora,
        )
        for p in productos
    ]
    with _DB_LOCK:
        with get_connection() as conn:
            conn.executemany(
                """
                INSERT INTO historial_precios (
                    tienda, sku, nombre, marca, categoria,
                    precio_normal, precio_oferta, precio_efectivo,
                    precio_unidad, imagen_url, url, comuna, origen, fecha_consulta
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()
    return len(rows)


def obtener_historial_producto(
    tienda: Optional[str] = None,
    sku: Optional[str] = None,
    nombre_like: Optional[str] = None,
    limit: int = 120,
) -> List[Dict[str, Any]]:
    """Devuelve serie temporal de precios ordenada cronológicamente."""
    query = """
        SELECT tienda, sku, nombre, marca, precio_normal, precio_oferta,
               precio_efectivo, precio_unidad, imagen_url, comuna, origen, fecha_consulta
        FROM historial_precios
        WHERE 1=1
    """
    params: List[Any] = []
    if tienda:
        query += " AND tienda = ?"
        params.append(tienda)
    if sku:
        query += " AND sku = ?"
        params.append(sku)
    if nombre_like:
        query += " AND LOWER(nombre) LIKE ?"
        params.append(f"%{nombre_like.lower()}%")

    query += " ORDER BY fecha_consulta ASC LIMIT ?"
    params.append(limit)

    with _DB_LOCK:
        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()

    result = []
    for r in rows:
        item = dict(r)
        item["fecha_cl"] = format_chile_ts(item["fecha_consulta"])
        result.append(item)
    return result


# --- CRUD Canasta de Seguimiento ---

def listar_canasta() -> List[Dict[str, Any]]:
    with _DB_LOCK:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, item_key, nombre, query_busqueda, categoria,
                       cantidad, imagen_url, unidad_referencia, creado_en, actualizado_en
                FROM canasta_items
                ORDER BY id DESC
                """
            ).fetchall()
    return [dict(r) for r in rows]


def agregar_o_actualizar_item_canasta(
    item_key: str,
    nombre: str,
    query_busqueda: str,
    categoria: str = "Despensa",
    cantidad: int = 1,
    imagen_url: Optional[str] = None,
    unidad_referencia: Optional[str] = None,
    sumar_si_existe: bool = True,
) -> Dict[str, Any]:
    ahora = now_utc_iso()
    cantidad = max(1, min(99, int(cantidad)))
    with _DB_LOCK:
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id, cantidad FROM canasta_items WHERE item_key = ?",
                (item_key,),
            ).fetchone()
            if existing:
                nueva_cant = min(99, (existing["cantidad"] + cantidad) if sumar_si_existe else cantidad)
                conn.execute(
                    """
                    UPDATE canasta_items
                    SET cantidad = ?,
                        nombre = COALESCE(?, nombre),
                        imagen_url = COALESCE(?, imagen_url),
                        actualizado_en = ?
                    WHERE item_key = ?
                    """,
                    (nueva_cant, nombre, imagen_url, ahora, item_key),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO canasta_items (
                        item_key, nombre, query_busqueda, categoria,
                        cantidad, imagen_url, unidad_referencia, creado_en, actualizado_en
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item_key,
                        nombre,
                        query_busqueda,
                        categoria,
                        cantidad,
                        imagen_url,
                        unidad_referencia,
                        ahora,
                        ahora,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM canasta_items WHERE item_key = ?", (item_key,)
            ).fetchone()
    return dict(row) if row else {}


def actualizar_cantidad_canasta(item_id: int, cantidad: int) -> Optional[Dict[str, Any]]:
    ahora = now_utc_iso()
    with _DB_LOCK:
        with get_connection() as conn:
            if cantidad <= 0:
                conn.execute("DELETE FROM canasta_items WHERE id = ?", (item_id,))
                conn.commit()
                return None
            cantidad = min(99, int(cantidad))
            conn.execute(
                "UPDATE canasta_items SET cantidad = ?, actualizado_en = ? WHERE id = ?",
                (cantidad, ahora, item_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM canasta_items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def eliminar_item_canasta(item_id: int) -> bool:
    with _DB_LOCK:
        with get_connection() as conn:
            cur = conn.execute("DELETE FROM canasta_items WHERE id = ?", (item_id,))
            conn.commit()
            return cur.rowcount > 0


def limpiar_canasta() -> None:
    with _DB_LOCK:
        with get_connection() as conn:
            conn.execute("DELETE FROM canasta_items")
            conn.commit()


# --- Preferencias & Config de Adaptadores ---

def get_preferencias() -> Dict[str, str]:
    with _DB_LOCK:
        with get_connection() as conn:
            rows = conn.execute("SELECT clave, valor FROM app_preferencias").fetchall()
    return {r["clave"]: r["valor"] for r in rows}


def set_preferencia(clave: str, valor: str) -> None:
    with _DB_LOCK:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO app_preferencias (clave, valor)
                VALUES (?, ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
                """,
                (clave, str(valor)),
            )
            conn.commit()


def load_adapters_config() -> Dict[str, Any]:
    ensure_data_dir()
    defaults: Dict[str, Any] = {
        "comuna": "Santiago",
        "modo_busqueda": "hibrido",  # 'hibrido' (live + catálogo fallback) | 'live' (solo APIs reales)
        "jumbo_api_key": os.environ.get("JUMBO_CONSTRUCTOR_KEY", ""),
        "lider_cookie": os.environ.get("LIDER_COOKIE", ""),
        "acuenta_cookie": os.environ.get("ACUENTA_COOKIE", ""),
        "unimarc_cookie": os.environ.get("UNIMARC_COOKIE", ""),
        "tottus_cookie": os.environ.get("TOTTUS_COOKIE", ""),
    }
    if CONFIG_PATH.exists():
        try:
            saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                defaults.update({k: v for k, v in saved.items() if v is not None})
        except Exception:
            pass
    return defaults


def save_adapters_config(updates: Dict[str, Any]) -> Dict[str, Any]:
    ensure_data_dir()
    current = load_adapters_config()
    allowed = {
        "comuna",
        "modo_busqueda",
        "jumbo_api_key",
        "lider_cookie",
        "acuenta_cookie",
        "unimarc_cookie",
        "tottus_cookie",
    }
    for k, v in updates.items():
        if k in allowed and v is not None:
            current[k] = str(v).strip()

    tmp_path = CONFIG_PATH.with_suffix(".tmp")
    with _DB_LOCK:
        tmp_path.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
        for attempt in range(4):
            try:
                os.replace(tmp_path, CONFIG_PATH)
                break
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep(0.08 * (attempt + 1))
    return current


def registrar_sync(comuna: str, total_productos: int, tiendas_activas: List[str], estado: str) -> None:
    with _DB_LOCK:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO sync_snapshots (fecha_sync, comuna, total_productos, tiendas_activas, estado)
                VALUES (?, ?, ?, ?, ?)
                """,
                (now_utc_iso(), comuna, total_productos, ",".join(tiendas_activas), estado),
            )
            conn.commit()


def obtener_ultimo_sync() -> Optional[Dict[str, Any]]:
    with _DB_LOCK:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM sync_snapshots ORDER BY id DESC LIMIT 1"
            ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["fecha_cl"] = format_chile_ts(d["fecha_sync"])
    return d
