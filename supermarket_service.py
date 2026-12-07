"""
Servicio central de búsqueda paralela, normalización de ofertas,
optimización de canasta multi-supermercado y exportación Excel (.xlsx).
"""

from __future__ import annotations

import asyncio
import io
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from adapters.acuenta import buscar_acuenta
from adapters.base import ProductoNormalizado, TIENDAS_META
from adapters.jumbo import buscar_jumbo
from adapters.lider import buscar_lider
from adapters.tottus import buscar_tottus
from adapters.unimarc import buscar_unimarc
from catalog_seed import (
    CATALOGO_BASE,
    CANASTAS_SUGERIDAS,
    buscar_en_catalogo_base,
    obtener_item_base_por_key,
)
import history_db


def _match_tokens(nombre_a: str, nombre_b: str) -> bool:
    tokens_a = {t for t in nombre_a.lower().split() if len(t) >= 3}
    tokens_b = {t for t in nombre_b.lower().split() if len(t) >= 3}
    if not tokens_a or not tokens_b:
        return False
    inter = tokens_a & tokens_b
    return len(inter) >= min(2, len(tokens_a))


async def buscar_unificado(
    query: str = "",
    categoria: str = "",
    solo_ofertas: bool = False,
    guardar: bool = True,
) -> Dict[str, Any]:
    """
    Consulta en paralelo los 5 supermercados + combina con catálogo base cuando
    un supermercado no tiene token/cookie o falla en vivo (en modo 'hibrido').
    """
    cfg = history_db.load_adapters_config()
    comuna = cfg.get("comuna", "Santiago")
    modo = cfg.get("modo_busqueda", "hibrido")

    live_results: List[ProductoNormalizado] = []
    adapter_status: List[Dict[str, Any]] = []

    q_clean = (query or "").strip()
    if q_clean:
        async with httpx.AsyncClient(verify=True) as client:
            tareas = [
                buscar_unimarc(client, q_clean, cfg.get("unimarc_cookie", "")),
                buscar_tottus(client, q_clean, cfg.get("tottus_cookie", "")),
                buscar_jumbo(client, q_clean, cfg.get("jumbo_api_key", "")),
                buscar_lider(client, q_clean, cfg.get("lider_cookie", "")),
                buscar_acuenta(client, q_clean, cfg.get("acuenta_cookie", "")),
            ]
            respuestas = await asyncio.gather(*tareas, return_exceptions=True)

        for idx, res in enumerate(respuestas):
            if isinstance(res, Exception):
                tienda_id = ["unimarc", "tottus", "jumbo", "lider", "acuenta"][idx]
                adapter_status.append(
                    {"tienda": tienda_id, "ok": False, "origen": "live", "detalle": str(res)[:100]}
                )
            else:
                prods, st = res
                live_results.extend(prods)
                adapter_status.append(st)
    else:
        for tid in TIENDAS_META:
            adapter_status.append(
                {"tienda": tid, "ok": True, "origen": "catalogo", "detalle": "Vitrina de ofertas"}
            )

    # En modo híbrido o cuando no hay query (vitrina inicial), completamos con el catálogo base
    tiendas_con_live = {p.tienda for p in live_results}
    consolidado: List[ProductoNormalizado] = list(live_results)

    if modo == "hibrido" or not q_clean:
        cat_items = buscar_en_catalogo_base(query=q_clean, categoria=categoria)
        for c_item in cat_items:
            # Si la tienda ya trajo resultados reales para la búsqueda actual, priorizamos lo real
            if q_clean and c_item.tienda in tiendas_con_live:
                continue
            # Si algún adaptador en vivo (ej. Tottus) trajo foto real de un producto equivalente, la reutilizamos
            if c_item.imagen_url and c_item.imagen_url.startswith("/api/v1/art/"):
                for l_item in live_results:
                    if l_item.imagen_url and l_item.imagen_url.startswith("http") and _match_tokens(c_item.nombre, l_item.nombre):
                        c_item.imagen_url = l_item.imagen_url
                        break
            consolidado.append(c_item)

    if solo_ofertas:
        consolidado = [p for p in consolidado if p.descuento_pct > 0]

    # Marcar el más barato dentro de cada grupo comparable (por item_key o nombre)
    min_por_grupo: Dict[str, int] = {}
    for p in consolidado:
        g_key = p.item_key or " ".join(sorted(p.nombre.lower().split()[:3]))
        if g_key not in min_por_grupo or p.precio_efectivo < min_por_grupo[g_key]:
            min_por_grupo[g_key] = p.precio_efectivo

    for p in consolidado:
        g_key = p.item_key or " ".join(sorted(p.nombre.lower().split()[:3]))
        if p.precio_efectivo == min_por_grupo.get(g_key):
            p.es_mas_barato = True

    consolidado.sort(key=lambda x: (x.precio_efectivo, -x.descuento_pct))

    if guardar and consolidado and q_clean:
        history_db.guardar_snapshots_precios(
            [p.model_dump() for p in consolidado],
            comuna=comuna,
        )

    # Agrupar vitrina comparativa por producto base cuando aplica
    tiendas_activas = sorted({p.tienda for p in consolidado})
    history_db.registrar_sync(comuna, len(consolidado), tiendas_activas, "ok")

    return {
        "query": q_clean,
        "comuna": comuna,
        "modo": modo,
        "total": len(consolidado),
        "productos": [p.model_dump() for p in consolidado],
        "adapters": adapter_status,
        "fecha_cl": history_db.format_chile_ts(),
    }


def obtener_vitrinas_destacadas() -> Dict[str, Any]:
    """
    Construye las vitrinas temáticas de supermercado para la vista inicial:
    - Más baratos por artículo (mostrando en qué súper conseguirlo)
    - Top descuentos de la semana
    - Canastas propuestas
    """
    todos = buscar_en_catalogo_base()
    por_item: Dict[str, List[ProductoNormalizado]] = {}
    for p in todos:
        key = p.item_key or p.sku
        por_item.setdefault(key, []).append(p)

    comparativas: List[Dict[str, Any]] = []
    for key, ofertas in por_item.items():
        ofertas.sort(key=lambda x: x.precio_efectivo)
        ganador = ofertas[0]
        mas_caro = ofertas[-1]
        ahorro = mas_caro.precio_efectivo - ganador.precio_efectivo
        ahorro_pct = int(round((ahorro / mas_caro.precio_efectivo) * 100)) if mas_caro.precio_efectivo > 0 else 0
        comparativas.append(
            {
                "item_key": key,
                "nombre": ganador.nombre,
                "marca": ganador.marca,
                "categoria": ganador.categoria,
                "imagen_url": ganador.imagen_url,
                "mejor_tienda": ganador.tienda,
                "mejor_tienda_nombre": ganador.tienda_nombre,
                "mejor_precio": ganador.precio_efectivo,
                "precio_normal_ganador": ganador.precio_normal,
                "descuento_pct": ganador.descuento_pct,
                "etiqueta_oferta": ganador.etiqueta_oferta,
                "precio_unidad": ganador.precio_unidad,
                "peor_tienda_nombre": mas_caro.tienda_nombre,
                "peor_precio": mas_caro.precio_efectivo,
                "ahorro_clp": ahorro,
                "ahorro_pct": ahorro_pct,
                "sku_ganador": ganador.sku,
                "ofertas_tiendas": [
                    {
                        "tienda": o.tienda,
                        "tienda_nombre": o.tienda_nombre,
                        "sku": o.sku,
                        "precio_efectivo": o.precio_efectivo,
                        "precio_normal": o.precio_normal,
                        "descuento_pct": o.descuento_pct,
                        "etiqueta_oferta": o.etiqueta_oferta,
                        "es_ganador": o.tienda == ganador.tienda,
                    }
                    for o in ofertas
                ],
            }
        )

    comparativas.sort(key=lambda x: (-x["ahorro_pct"], x["mejor_precio"]))

    return {
        "destacados": comparativas,
        "canastas_sugeridas": CANASTAS_SUGERIDAS,
        "tiendas": list(TIENDAS_META.values()),
        "fecha_cl": history_db.format_chile_ts(),
    }


def _resolver_precios_item_canasta(item: Dict[str, Any]) -> Dict[str, ProductoNormalizado]:
    """Obtiene precios por cada supermercado para un ítem de la canasta."""
    por_tienda: Dict[str, ProductoNormalizado] = {}
    base = obtener_item_base_por_key(item["item_key"])
    if base:
        for p in buscar_en_catalogo_base(query=""):
            if p.item_key == item["item_key"]:
                por_tienda[p.tienda] = p

    # Buscar si existen snapshots más recientes en vivo en SQLite para ese producto
    if not por_tienda:
        rows = history_db.obtener_historial_producto(nombre_like=item["query_busqueda"], limit=40)
        for r in reversed(rows):
            t = r["tienda"]
            if t not in por_tienda:
                por_tienda[t] = ProductoNormalizado(
                    tienda=t,
                    tienda_nombre=TIENDAS_META.get(t, {}).get("nombre", t.capitalize()),
                    sku=r["sku"],
                    nombre=r["nombre"],
                    marca=r.get("marca") or "",
                    categoria=item.get("categoria", "Despensa"),
                    precio_normal=r["precio_normal"],
                    precio_oferta=r.get("precio_oferta"),
                    precio_efectivo=r["precio_efectivo"],
                    descuento_pct=0,
                    precio_unidad=r.get("precio_unidad"),
                    imagen_url=r.get("imagen_url") or item.get("imagen_url"),
                    origen=r.get("origen", "live"),
                    item_key=item["item_key"],
                )
    return por_tienda


def calcular_optimizacion_canasta() -> Dict[str, Any]:
    """
    Calcula:
    1) Costo total de la canasta comprando todo en un único supermercado (los 5 comparados)
    2) Costo óptimo de 'Compra Inteligente Mixta' eligiendo el súper más barato por producto
    3) Ahorro vs el supermercado más caro y vs la mejor opción única
    4) Estado frente al presupuesto objetivo configurado
    """
    items = history_db.listar_canasta()
    prefs = history_db.get_preferencias()
    presupuesto_obj = int(prefs.get("presupuesto_objetivo", "45000") or 45000)

    totales_tienda: Dict[str, Dict[str, Any]] = {
        tid: {
            "tienda": tid,
            "tienda_nombre": meta["nombre"],
            "color": meta["color"],
            "total_clp": 0,
            "items_encontrados": 0,
            "items_faltantes": 0,
        }
        for tid, meta in TIENDAS_META.items()
    }

    detalle_items: List[Dict[str, Any]] = []
    compra_mixta_por_tienda: Dict[str, List[Dict[str, Any]]] = {tid: [] for tid in TIENDAS_META}
    total_mixto = 0

    for item in items:
        cant = int(item["cantidad"])
        precios = _resolver_precios_item_canasta(item)
        if not precios:
            continue

        ordenados = sorted(precios.values(), key=lambda x: x.precio_efectivo)
        mejor = ordenados[0]
        peor = ordenados[-1]

        subtotal_mejor = mejor.precio_efectivo * cant
        subtotal_peor = peor.precio_efectivo * cant
        total_mixto += subtotal_mejor

        compra_mixta_por_tienda[mejor.tienda].append(
            {
                "item_id": item["id"],
                "nombre": item["nombre"],
                "cantidad": cant,
                "precio_unitario": mejor.precio_efectivo,
                "subtotal": subtotal_mejor,
                "imagen_url": item.get("imagen_url") or mejor.imagen_url,
            }
        )

        matriz_item: Dict[str, Any] = {}
        for tid in TIENDAS_META:
            p_t = precios.get(tid)
            if p_t:
                sub = p_t.precio_efectivo * cant
                totales_tienda[tid]["total_clp"] += sub
                totales_tienda[tid]["items_encontrados"] += 1
                matriz_item[tid] = {
                    "precio_unit": p_t.precio_efectivo,
                    "subtotal": sub,
                    "es_mejor": tid == mejor.tienda,
                }
            else:
                totales_tienda[tid]["items_faltantes"] += 1
                matriz_item[tid] = None

        detalle_items.append(
            {
                "id": item["id"],
                "item_key": item["item_key"],
                "nombre": item["nombre"],
                "categoria": item["categoria"],
                "cantidad": cant,
                "imagen_url": item.get("imagen_url") or mejor.imagen_url,
                "mejor_tienda": mejor.tienda,
                "mejor_tienda_nombre": mejor.tienda_nombre,
                "mejor_precio_unit": mejor.precio_efectivo,
                "subtotal_mejor": subtotal_mejor,
                "peor_precio_unit": peor.precio_efectivo,
                "ahorro_item": subtotal_peor - subtotal_mejor,
                "precio_unidad": mejor.precio_unidad,
                "matriz_tiendas": matriz_item,
            }
        )

    ranking_tiendas = sorted(
        [t for t in totales_tienda.values() if t["items_encontrados"] > 0],
        key=lambda x: (-x["items_encontrados"], x["total_clp"]),
    )

    ganador_unico = ranking_tiendas[0] if ranking_tiendas else None
    mas_caro = ranking_tiendas[-1] if ranking_tiendas else None

    ahorro_vs_caro_unico = (
        (mas_caro["total_clp"] - ganador_unico["total_clp"])
        if (ganador_unico and mas_caro)
        else 0
    )
    ahorro_mixta_vs_caro = (mas_caro["total_clp"] - total_mixto) if mas_caro else 0
    ahorro_mixta_vs_unico = (
        (ganador_unico["total_clp"] - total_mixto) if ganador_unico else 0
    )

    # Limpiar tiendas vacías en compra mixta
    plan_mixto = [
        {
            "tienda": tid,
            "tienda_nombre": TIENDAS_META[tid]["nombre"],
            "color": TIENDAS_META[tid]["color"],
            "subtotal_tienda": sum(x["subtotal"] for x in prods),
            "productos": prods,
        }
        for tid, prods in compra_mixta_por_tienda.items()
        if prods
    ]
    plan_mixto.sort(key=lambda x: -x["subtotal_tienda"])

    return {
        "total_items_distintos": len(detalle_items),
        "total_unidades": sum(d["cantidad"] for d in detalle_items),
        "presupuesto_objetivo": presupuesto_obj,
        "bajo_presupuesto_mixto": total_mixto <= presupuesto_obj,
        "bajo_presupuesto_unico": (ganador_unico["total_clp"] <= presupuesto_obj) if ganador_unico else True,
        "total_compra_mixta": total_mixto,
        "ahorro_mixta_vs_caro": ahorro_mixta_vs_caro,
        "ahorro_mixta_vs_unico": ahorro_mixta_vs_unico,
        "ahorro_unico_vs_caro": ahorro_vs_caro_unico,
        "ganador_unico": ganador_unico,
        "mas_caro": mas_caro,
        "ranking_tiendas": ranking_tiendas,
        "plan_compra_mixta": plan_mixto,
        "items": detalle_items,
        "fecha_cl": history_db.format_chile_ts(),
    }


def aplicar_canasta_sugerida(canasta_id: str, reemplazar: bool = True) -> Dict[str, Any]:
    """Carga una de las canastas sugeridas en la BD SQLite del usuario."""
    objetivo = next((c for c in CANASTAS_SUGERIDAS if c["id"] == canasta_id), None)
    if not objetivo:
        raise ValueError(f"Canasta sugerida '{canasta_id}' no encontrada")

    if reemplazar:
        history_db.limpiar_canasta()

    for entry in objetivo["items"]:
        base = obtener_item_base_por_key(entry["item_key"])
        if not base:
            continue
        history_db.agregar_o_actualizar_item_canasta(
            item_key=base["item_key"],
            nombre=base["nombre"],
            query_busqueda=base["nombre"],
            categoria=base["categoria"],
            cantidad=entry["cantidad"],
            imagen_url=f"/api/v1/art/{base['art_slug']}.svg",
            sumar_si_existe=not reemplazar,
        )
    return calcular_optimizacion_canasta()


def sembrar_historial_inicial_si_vacio() -> None:
    """
    Si historial_precios está vacío en el primer arranque, genera 10 días de
    snapshots históricos realistas para que los gráficos de evolución funcionen al instante,
    y carga la Canasta Básica Familiar si la canasta del usuario está vacía.
    """
    with history_db.get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM historial_precios").fetchone()[0]
        basket_count = conn.execute("SELECT COUNT(*) FROM canasta_items").fetchone()[0]

    if basket_count == 0:
        aplicar_canasta_sugerida("basica-mensual", reemplazar=True)

    if count > 0:
        return

    rng = random.Random(2026)
    ahora = datetime.now(timezone.utc)
    rows = []
    for dias_atras in range(9, -1, -1):
        ts = (ahora - timedelta(days=dias_atras)).replace(hour=13, minute=30, second=0).isoformat()
        for prod in CATALOGO_BASE:
            art_url = f"/api/v1/art/{prod['art_slug']}.svg"
            for tienda, pinfo in prod["precios"].items():
                base_ef = pinfo["oferta"] or pinfo["normal"]
                # Pequeña variación realista +-5% en días previos, exacto en día 0
                factor = 1.0 if dias_atras == 0 else rng.uniform(0.95, 1.07)
                p_ef = int(round((base_ef * factor) / 10.0) * 10)
                p_norm = max(p_ef, pinfo["normal"])
                p_ofer = p_ef if p_ef < p_norm else None
                rows.append(
                    (
                        tienda,
                        pinfo["sku"],
                        prod["nombre"],
                        prod["marca"],
                        prod["categoria"],
                        p_norm,
                        p_ofer,
                        p_ef,
                        None,
                        art_url,
                        f"https://www.{tienda}.cl",
                        "Santiago",
                        "catalogo",
                        ts,
                    )
                )

    with history_db._DB_LOCK:
        with history_db.get_connection() as conn:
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


def generar_excel_canasta() -> bytes:
    """Genera archivo .xlsx estilizado con el comparativo de supermercados y plan mixto."""
    opt = calcular_optimizacion_canasta()
    wb = Workbook()

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    sub_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    win_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="F8FAFC")
    bold_font = Font(name="Calibri", size=11, bold=True, color="0F172A")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    # Hoja 1: Resumen Comparativo
    ws1 = wb.active
    ws1.title = "Resumen Presupuesto"
    ws1.append(["SuperMarket-Monitor - Comparador de Canasta y Presupuesto", "", f"Generado: {opt['fecha_cl']}"])
    ws1.append([])
    ws1.append(["Estrategia / Supermercado", "Productos Cubiertos", "Total CLP", "Estado Presupuesto"])

    for col in range(1, 5):
        c = ws1.cell(row=3, column=col)
        c.fill = header_fill
        c.font = header_font
        c.border = thin_border

    ws1.append([
        "⚡ Compra Inteligente Mixta (Más barato por producto)",
        opt["total_items_distintos"],
        opt["total_compra_mixta"],
        "Dentro de presupuesto" if opt["bajo_presupuesto_mixto"] else "Sobre presupuesto",
    ])
    for col in range(1, 5):
        cell = ws1.cell(row=4, column=col)
        cell.fill = win_fill
        cell.font = bold_font
        cell.border = thin_border
    ws1.cell(row=4, column=3).number_format = '"$"#,##0'

    for r_idx, t in enumerate(opt["ranking_tiendas"], start=5):
        ws1.append([
            t["tienda_nombre"],
            t["items_encontrados"],
            t["total_clp"],
            f"Ahorro vs más caro: ${(opt['mas_caro']['total_clp'] - t['total_clp']):,}".replace(",", ".") if opt["mas_caro"] else "-",
        ])
        for col in range(1, 5):
            cell = ws1.cell(row=r_idx, column=col)
            cell.border = thin_border
        ws1.cell(row=r_idx, column=3).number_format = '"$"#,##0'

    ws1.freeze_panes = "A4"

    # Hoja 2: Detalle por Producto
    ws2 = wb.create_sheet(title="Detalle Canasta")
    headers2 = [
        "Producto", "Categoría", "Cantidad", "Mejor Supermercado",
        "Mejor Precio Unit.", "Subtotal Óptimo",
        "Unimarc", "Tottus", "Jumbo", "Lider", "aCuenta", "Ahorro Ítem"
    ]
    ws2.append(headers2)
    for col in range(1, len(headers2) + 1):
        c = ws2.cell(row=1, column=col)
        c.fill = sub_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center")
        c.border = thin_border

    for r_idx, it in enumerate(opt["items"], start=2):
        m = it["matriz_tiendas"]
        row_vals = [
            it["nombre"],
            it["categoria"],
            it["cantidad"],
            it["mejor_tienda_nombre"],
            it["mejor_precio_unit"],
            it["subtotal_mejor"],
            m["unimarc"]["subtotal"] if m.get("unimarc") else None,
            m["tottus"]["subtotal"] if m.get("tottus") else None,
            m["jumbo"]["subtotal"] if m.get("jumbo") else None,
            m["lider"]["subtotal"] if m.get("lider") else None,
            m["acuenta"]["subtotal"] if m.get("acuenta") else None,
            it["ahorro_item"],
        ]
        ws2.append(row_vals)
        for col in range(1, len(headers2) + 1):
            c = ws2.cell(row=r_idx, column=col)
            c.border = thin_border
            if col >= 5:
                c.number_format = '"$"#,##0'

    ws2.freeze_panes = "A2"

    for ws in (ws1, ws2):
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(46, max(14, max_len + 4))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
