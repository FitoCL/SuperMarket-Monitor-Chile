"""
Catálogo base chileno multi-supermercado (Unimarc, Tottus, Jumbo, Lider, aCuenta)
y canastas sugeridas de presupuesto para que el usuario compare desde el primer segundo,
incluso antes de configurar cookies/keys de cadenas con WAF o sin conexión.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from adapters.base import ProductoNormalizado, construir_producto

# Productos de referencia de la canasta chilena con precios realistas en CLP
CATALOGO_BASE: List[Dict[str, Any]] = [
    {
        "item_key": "arroz-tucapel-1kg",
        "nombre": "Arroz Grado 1 Tucapel 1 kg",
        "marca": "Tucapel",
        "categoria": "Abarrotes",
        "art_slug": "arroz",
        "tags": ["arroz", "tucapel", "grado 1", "despensa", "abarrotes", "canasta"],
        "precios": {
            "acuenta": {"normal": 1690, "oferta": 1390, "sku": "AC-ARR-101", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 1750, "oferta": 1490, "sku": "LD-ARR-101", "etiqueta": "Mi Club Lider"},
            "unimarc": {"normal": 1850, "oferta": 1590, "sku": "UN-ARR-101", "etiqueta": "Club Unimarc"},
            "tottus": {"normal": 1890, "oferta": 1650, "sku": "TT-ARR-101", "etiqueta": "Precio CMR"},
            "jumbo": {"normal": 1990, "oferta": None, "sku": "JB-ARR-101", "etiqueta": None},
        },
    },
    {
        "item_key": "aceite-miraflores-1l",
        "nombre": "Aceite Maravilla Miraflores 1 L",
        "marca": "Miraflores",
        "categoria": "Abarrotes",
        "art_slug": "aceite",
        "tags": ["aceite", "maravilla", "miraflores", "1l", "abarrotes"],
        "precios": {
            "lider": {"normal": 2690, "oferta": 1990, "sku": "LD-ACE-202", "etiqueta": "Ahorra Ya"},
            "acuenta": {"normal": 2490, "oferta": 2050, "sku": "AC-ACE-202", "etiqueta": "Precio Bodega"},
            "tottus": {"normal": 2790, "oferta": 2190, "sku": "TT-ACE-202", "etiqueta": "Oferta CMR"},
            "unimarc": {"normal": 2890, "oferta": 2350, "sku": "UN-ACE-202", "etiqueta": "Club Unimarc"},
            "jumbo": {"normal": 2990, "oferta": 2590, "sku": "JB-ACE-202", "etiqueta": "Jumbo Prime"},
        },
    },
    {
        "item_key": "leche-soprole-1l",
        "nombre": "Leche Entera Natural Soprole 1 L",
        "marca": "Soprole",
        "categoria": "Lácteos",
        "art_slug": "leche",
        "tags": ["leche", "soprole", "entera", "lacteos", "desayuno"],
        "precios": {
            "tottus": {"normal": 1290, "oferta": 990, "sku": "TT-LEC-303", "etiqueta": "Precio CMR"},
            "acuenta": {"normal": 1150, "oferta": 1020, "sku": "AC-LEC-303", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 1250, "oferta": 1050, "sku": "LD-LEC-303", "etiqueta": "Mi Club"},
            "unimarc": {"normal": 1290, "oferta": 1090, "sku": "UN-LEC-303", "etiqueta": "Club Unimarc"},
            "jumbo": {"normal": 1350, "oferta": 1190, "sku": "JB-LEC-303", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "pan-molde-ideal-560g",
        "nombre": "Pan de Molde Blanco Ideal 560 g",
        "marca": "Ideal",
        "categoria": "Panadería",
        "art_slug": "pan",
        "tags": ["pan", "molde", "ideal", "desayuno", "once"],
        "precios": {
            "unimarc": {"normal": 2390, "oferta": 1890, "sku": "UN-PAN-404", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 2190, "oferta": 1950, "sku": "AC-PAN-404", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 2350, "oferta": 1990, "sku": "LD-PAN-404", "etiqueta": "Mi Club"},
            "tottus": {"normal": 2450, "oferta": 2150, "sku": "TT-PAN-404", "etiqueta": "Oferta"},
            "jumbo": {"normal": 2490, "oferta": None, "sku": "JB-PAN-404", "etiqueta": None},
        },
    },
    {
        "item_key": "huevos-blancos-12un",
        "nombre": "Huevos Blancos Grande 12 un",
        "marca": "Cintazul",
        "categoria": "Lácteos",
        "art_slug": "huevos",
        "tags": ["huevos", "blancos", "docena", "desayuno", "lacteos"],
        "precios": {
            "acuenta": {"normal": 3290, "oferta": 2790, "sku": "AC-HUE-505", "etiqueta": "Bodega"},
            "lider": {"normal": 3490, "oferta": 2990, "sku": "LD-HUE-505", "etiqueta": "Mi Club"},
            "tottus": {"normal": 3590, "oferta": 3190, "sku": "TT-HUE-505", "etiqueta": "CMR"},
            "unimarc": {"normal": 3690, "oferta": 3290, "sku": "UN-HUE-505", "etiqueta": "Club Unimarc"},
            "jumbo": {"normal": 3890, "oferta": 3490, "sku": "JB-HUE-505", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "fideos-lucchetti-400g",
        "nombre": "Fideos Tallarín N°77 Lucchetti 400 g",
        "marca": "Lucchetti",
        "categoria": "Abarrotes",
        "art_slug": "fideos",
        "tags": ["fideos", "tallarin", "pasta", "lucchetti", "abarrotes"],
        "precios": {
            "acuenta": {"normal": 990, "oferta": 750, "sku": "AC-FID-606", "etiqueta": "Precio Bodega"},
            "unimarc": {"normal": 1090, "oferta": 790, "sku": "UN-FID-606", "etiqueta": "3x2 / Club"},
            "lider": {"normal": 1050, "oferta": 850, "sku": "LD-FID-606", "etiqueta": "Mi Club"},
            "tottus": {"normal": 1090, "oferta": 890, "sku": "TT-FID-606", "etiqueta": "CMR"},
            "jumbo": {"normal": 1150, "oferta": 990, "sku": "JB-FID-606", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "salsa-pomarola-200g",
        "nombre": "Salsa de Tomate Tradicional Pomarola 200 g",
        "marca": "Pomarola",
        "categoria": "Abarrotes",
        "art_slug": "salsa",
        "tags": ["salsa", "tomate", "pomarola", "abarrotes"],
        "precios": {
            "unimarc": {"normal": 750, "oferta": 520, "sku": "UN-SAL-707", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 690, "oferta": 550, "sku": "AC-SAL-707", "etiqueta": "Bodega"},
            "lider": {"normal": 720, "oferta": 590, "sku": "LD-SAL-707", "etiqueta": "Mi Club"},
            "tottus": {"normal": 790, "oferta": 620, "sku": "TT-SAL-707", "etiqueta": "CMR"},
            "jumbo": {"normal": 820, "oferta": None, "sku": "JB-SAL-707", "etiqueta": None},
        },
    },
    {
        "item_key": "azucar-iansa-1kg",
        "nombre": "Azúcar Blanca Granulada Iansa 1 kg",
        "marca": "Iansa",
        "categoria": "Abarrotes",
        "art_slug": "azucar",
        "tags": ["azucar", "iansa", "1kg", "abarrotes", "desayuno"],
        "precios": {
            "acuenta": {"normal": 1350, "oferta": 1150, "sku": "AC-AZU-808", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 1390, "oferta": 1190, "sku": "LD-AZU-808", "etiqueta": "Mi Club"},
            "tottus": {"normal": 1450, "oferta": 1250, "sku": "TT-AZU-808", "etiqueta": "CMR"},
            "unimarc": {"normal": 1490, "oferta": 1290, "sku": "UN-AZU-808", "etiqueta": "Club"},
            "jumbo": {"normal": 1550, "oferta": None, "sku": "JB-AZU-808", "etiqueta": None},
        },
    },
    {
        "item_key": "cafe-nescafe-170g",
        "nombre": "Café Instantáneo Nescafé Tradición 170 g",
        "marca": "Nescafé",
        "categoria": "Desayuno",
        "art_slug": "cafe",
        "tags": ["cafe", "nescafe", "tradicion", "desayuno", "once"],
        "precios": {
            "tottus": {"normal": 6490, "oferta": 4690, "sku": "TT-CAF-909", "etiqueta": "Super CMR -28%"},
            "lider": {"normal": 6290, "oferta": 4890, "sku": "LD-CAF-909", "etiqueta": "Mi Club"},
            "unimarc": {"normal": 6490, "oferta": 4990, "sku": "UN-CAF-909", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 5990, "oferta": 5190, "sku": "AC-CAF-909", "etiqueta": "Bodega"},
            "jumbo": {"normal": 6690, "oferta": 5490, "sku": "JB-CAF-909", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "cafe-nescafe-fina-seleccion-140g",
        "nombre": "Café Liofilizado Nescafé Fina Selección Doypack 140 g",
        "marca": "Nescafé",
        "categoria": "Desayuno",
        "art_slug": "cafe",
        "tags": ["cafe", "liofilizado", "fina", "seleccion", "relleno", "doypack", "nescafe", "140g", "140 gr", "desayuno"],
        "precios": {
            "acuenta": {"normal": 6490, "oferta": 5290, "sku": "AC-CAF-910", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 6690, "oferta": 5490, "sku": "00844529177097", "etiqueta": "Mi Club Lider"},
            "unimarc": {"normal": 6790, "oferta": 5690, "sku": "UN-CAF-910", "etiqueta": "Club Unimarc"},
            "tottus": {"normal": 6890, "oferta": 5790, "sku": "TT-CAF-910", "etiqueta": "Precio CMR"},
            "jumbo": {"normal": 6990, "oferta": 5990, "sku": "JB-CAF-910", "etiqueta": "Jumbo Prime"},
        },
    },
    {
        "item_key": "mantequilla-soprole-250g",
        "nombre": "Mantequilla con Sal Soprole 250 g",
        "marca": "Soprole",
        "categoria": "Lácteos",
        "art_slug": "mantequilla",
        "tags": ["mantequilla", "soprole", "lacteos", "desayuno", "once"],
        "precios": {
            "lider": {"normal": 3190, "oferta": 2490, "sku": "LD-MAN-110", "etiqueta": "Mi Club Lider"},
            "acuenta": {"normal": 2990, "oferta": 2590, "sku": "AC-MAN-110", "etiqueta": "Bodega"},
            "tottus": {"normal": 3290, "oferta": 2690, "sku": "TT-MAN-110", "etiqueta": "CMR"},
            "unimarc": {"normal": 3290, "oferta": 2790, "sku": "UN-MAN-110", "etiqueta": "Club"},
            "jumbo": {"normal": 3390, "oferta": 2890, "sku": "JB-MAN-110", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "queso-gauda-colun-500g",
        "nombre": "Queso Gauda Laminado Colun 500 g",
        "marca": "Colun",
        "categoria": "Lácteos",
        "art_slug": "queso",
        "tags": ["queso", "gauda", "colun", "lacteos", "once"],
        "precios": {
            "jumbo": {"normal": 5990, "oferta": 4590, "sku": "JB-QUE-111", "etiqueta": "Oferta Prime -23%"},
            "lider": {"normal": 5890, "oferta": 4790, "sku": "LD-QUE-111", "etiqueta": "Mi Club"},
            "tottus": {"normal": 5990, "oferta": 4890, "sku": "TT-QUE-111", "etiqueta": "CMR"},
            "unimarc": {"normal": 6190, "oferta": 4990, "sku": "UN-QUE-111", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 5690, "oferta": 5090, "sku": "AC-QUE-111", "etiqueta": "Bodega"},
        },
    },
    {
        "item_key": "pollo-trutro-1kg",
        "nombre": "Trutro Entero de Pollo Súper Pollo 1 kg",
        "marca": "Súper Pollo",
        "categoria": "Carnes",
        "art_slug": "pollo",
        "tags": ["pollo", "trutro", "super pollo", "carnes"],
        "precios": {
            "acuenta": {"normal": 3490, "oferta": 2790, "sku": "AC-POL-112", "etiqueta": "Precio Bodega"},
            "lider": {"normal": 3690, "oferta": 2990, "sku": "LD-POL-112", "etiqueta": "Mi Club"},
            "unimarc": {"normal": 3790, "oferta": 3190, "sku": "UN-POL-112", "etiqueta": "Club Unimarc"},
            "tottus": {"normal": 3890, "oferta": 3290, "sku": "TT-POL-112", "etiqueta": "CMR"},
            "jumbo": {"normal": 4190, "oferta": 3590, "sku": "JB-POL-112", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "palta-hass-1kg",
        "nombre": "Palta Hass Chilena Malla 1 kg",
        "marca": "Frutas de Chile",
        "categoria": "Frutas y Verduras",
        "art_slug": "palta",
        "tags": ["palta", "hass", "verduras", "frutas", "once", "asado"],
        "precios": {
            "tottus": {"normal": 4990, "oferta": 3690, "sku": "TT-PAL-113", "etiqueta": "Miércoles Fresco"},
            "lider": {"normal": 4890, "oferta": 3890, "sku": "LD-PAL-113", "etiqueta": "Mi Club"},
            "acuenta": {"normal": 4590, "oferta": 3990, "sku": "AC-PAL-113", "etiqueta": "Bodega"},
            "unimarc": {"normal": 4990, "oferta": 4190, "sku": "UN-PAL-113", "etiqueta": "Club"},
            "jumbo": {"normal": 5490, "oferta": 4490, "sku": "JB-PAL-113", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "papel-confort-4un",
        "nombre": "Papel Higiénico Doble Hoja Confort 4 rollos",
        "marca": "Confort",
        "categoria": "Aseo y Hogar",
        "art_slug": "papel",
        "tags": ["papel", "higienico", "confort", "aseo", "hogar"],
        "precios": {
            "acuenta": {"normal": 2490, "oferta": 1890, "sku": "AC-PAP-114", "etiqueta": "Bodega -24%"},
            "unimarc": {"normal": 2690, "oferta": 1990, "sku": "UN-PAP-114", "etiqueta": "Club Unimarc"},
            "lider": {"normal": 2590, "oferta": 2090, "sku": "LD-PAP-114", "etiqueta": "Mi Club"},
            "tottus": {"normal": 2690, "oferta": 2190, "sku": "TT-PAP-114", "etiqueta": "CMR"},
            "jumbo": {"normal": 2790, "oferta": None, "sku": "JB-PAP-114", "etiqueta": None},
        },
    },
    {
        "item_key": "detergente-omo-3l",
        "nombre": "Detergente Líquido Omo Matic 3 L",
        "marca": "Omo",
        "categoria": "Aseo y Hogar",
        "art_slug": "detergente",
        "tags": ["detergente", "omo", "matic", "aseo", "hogar", "lavado"],
        "precios": {
            "lider": {"normal": 11990, "oferta": 7990, "sku": "LD-DET-115", "etiqueta": "Oferta -33%"},
            "tottus": {"normal": 11990, "oferta": 8290, "sku": "TT-DET-115", "etiqueta": "Precio CMR"},
            "acuenta": {"normal": 10990, "oferta": 8490, "sku": "AC-DET-115", "etiqueta": "Bodega"},
            "unimarc": {"normal": 12490, "oferta": 8990, "sku": "UN-DET-115", "etiqueta": "Club Unimarc"},
            "jumbo": {"normal": 12990, "oferta": 9490, "sku": "JB-DET-115", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "lavaloza-quix-750ml",
        "nombre": "Lavaloza Concentrado Quix Limón 750 ml",
        "marca": "Quix",
        "categoria": "Aseo y Hogar",
        "art_slug": "lavaloza",
        "tags": ["lavaloza", "quix", "aseo", "hogar", "cocina"],
        "precios": {
            "unimarc": {"normal": 2690, "oferta": 1890, "sku": "UN-LAV-116", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 2390, "oferta": 1950, "sku": "AC-LAV-116", "etiqueta": "Bodega"},
            "lider": {"normal": 2590, "oferta": 1990, "sku": "LD-LAV-116", "etiqueta": "Mi Club"},
            "tottus": {"normal": 2650, "oferta": 2150, "sku": "TT-LAV-116", "etiqueta": "CMR"},
            "jumbo": {"normal": 2790, "oferta": None, "sku": "JB-LAV-116", "etiqueta": None},
        },
    },
    {
        "item_key": "cocacola-15l",
        "nombre": "Bebida Coca-Cola Original 1.5 L",
        "marca": "Coca-Cola",
        "categoria": "Bebidas",
        "art_slug": "bebida",
        "tags": ["bebida", "coca cola", "gaseosa", "asado", "bebidas"],
        "precios": {
            "unimarc": {"normal": 2190, "oferta": 1590, "sku": "UN-BEB-117", "etiqueta": "Club Unimarc"},
            "acuenta": {"normal": 1990, "oferta": 1650, "sku": "AC-BEB-117", "etiqueta": "Bodega"},
            "lider": {"normal": 2150, "oferta": 1690, "sku": "LD-BEB-117", "etiqueta": "Mi Club"},
            "tottus": {"normal": 2190, "oferta": 1790, "sku": "TT-BEB-117", "etiqueta": "CMR"},
            "jumbo": {"normal": 2290, "oferta": 1890, "sku": "JB-BEB-117", "etiqueta": "Prime"},
        },
    },
    {
        "item_key": "sobrecostilla-vacuno-1kg",
        "nombre": "Sobrecostilla Vacuno Nacional 1 kg",
        "marca": "Carnes del Sur",
        "categoria": "Carnes",
        "art_slug": "carne",
        "tags": ["carne", "sobrecostilla", "vacuno", "asado", "carnes"],
        "precios": {
            "jumbo": {"normal": 9490, "oferta": 7490, "sku": "JB-CAR-118", "etiqueta": "Cortes Prime -21%"},
            "lider": {"normal": 9290, "oferta": 7690, "sku": "LD-CAR-118", "etiqueta": "Mi Club"},
            "tottus": {"normal": 9390, "oferta": 7890, "sku": "TT-CAR-118", "etiqueta": "CMR"},
            "unimarc": {"normal": 9590, "oferta": 7990, "sku": "UN-CAR-118", "etiqueta": "Club Parrillero"},
            "acuenta": {"normal": 8890, "oferta": 8190, "sku": "AC-CAR-118", "etiqueta": "Bodega"},
        },
    },
]

CANASTAS_SUGERIDAS: List[Dict[str, Any]] = [
    {
        "id": "basica-mensual",
        "titulo": "Canasta Básica Familiar",
        "descripcion": "Esenciales de despensa y proteínas para la semana",
        "icono": "🛒",
        "items": [
            {"item_key": "arroz-tucapel-1kg", "cantidad": 2},
            {"item_key": "aceite-miraflores-1l", "cantidad": 1},
            {"item_key": "leche-soprole-1l", "cantidad": 4},
            {"item_key": "huevos-blancos-12un", "cantidad": 1},
            {"item_key": "fideos-lucchetti-400g", "cantidad": 3},
            {"item_key": "salsa-pomarola-200g", "cantidad": 3},
            {"item_key": "azucar-iansa-1kg", "cantidad": 1},
            {"item_key": "pollo-trutro-1kg", "cantidad": 2},
        ],
    },
    {
        "id": "desayuno-once",
        "titulo": "Desayuno & Once Chilena",
        "descripcion": "Pan, lácteos, café y palta al menor precio",
        "icono": "☕",
        "items": [
            {"item_key": "pan-molde-ideal-560g", "cantidad": 2},
            {"item_key": "leche-soprole-1l", "cantidad": 2},
            {"item_key": "cafe-nescafe-170g", "cantidad": 1},
            {"item_key": "mantequilla-soprole-250g", "cantidad": 1},
            {"item_key": "queso-gauda-colun-500g", "cantidad": 1},
            {"item_key": "palta-hass-1kg", "cantidad": 1},
        ],
    },
    {
        "id": "aseo-hogar",
        "titulo": "Aseo & Hogar Inteligente",
        "descripcion": "Packs de limpieza comparados por litro y unidad",
        "icono": "🧼",
        "items": [
            {"item_key": "detergente-omo-3l", "cantidad": 1},
            {"item_key": "papel-confort-4un", "cantidad": 2},
            {"item_key": "lavaloza-quix-750ml", "cantidad": 1},
        ],
    },
    {
        "id": "asado-finde",
        "titulo": "Asado Fin de Semana",
        "descripcion": "Vacuno, pollo, bebidas y palta para compartir",
        "icono": "🥩",
        "items": [
            {"item_key": "sobrecostilla-vacuno-1kg", "cantidad": 2},
            {"item_key": "pollo-trutro-1kg", "cantidad": 1},
            {"item_key": "palta-hass-1kg", "cantidad": 1},
            {"item_key": "cocacola-15l", "cantidad": 2},
        ],
    },
]


def _sin_tildes(texto: str) -> str:
    return (
        texto.lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ü", "u")
    )


def buscar_en_catalogo_base(query: str = "", categoria: str = "") -> List[ProductoNormalizado]:
    """Busca en el catálogo base de referencia y retorna ProductoNormalizado por tienda."""
    q = _sin_tildes((query or "").strip())
    cat = (categoria or "").strip().lower()
    resultados: List[ProductoNormalizado] = []

    for prod in CATALOGO_BASE:
        if cat and cat != "todas" and prod["categoria"].lower() != cat:
            continue
        if q:
            haystack = _sin_tildes(" ".join([prod["nombre"], prod["marca"], prod["categoria"], *prod["tags"]]))
            tokens = [t for t in q.split() if len(t) >= 2]
            if tokens:
                hits = sum(1 for tok in tokens if tok in haystack)
                min_hits = 1 if len(tokens) <= 2 else max(2, len(tokens) // 2)
                if hits < min_hits:
                    continue

        art_url = f"/api/v1/art/{prod['art_slug']}.svg"
        for tienda, info in prod["precios"].items():
            item = construir_producto(
                tienda=tienda,
                sku=info["sku"],
                nombre=prod["nombre"],
                marca=prod["marca"],
                categoria=prod["categoria"],
                precio_normal=info["normal"],
                precio_oferta=info.get("oferta"),
                imagen_url=art_url,
                url=f"https://www.{tienda}.cl",
                origen="catalogo",
                etiqueta_oferta=info.get("etiqueta"),
                item_key=prod["item_key"],
            )
            if item:
                resultados.append(item)

    return resultados


def obtener_item_base_por_key(item_key: str) -> Optional[Dict[str, Any]]:
    for prod in CATALOGO_BASE:
        if prod["item_key"] == item_key:
            return prod
    return None
