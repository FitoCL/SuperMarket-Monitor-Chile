"""
Generador de ilustraciones SVG vectoriales estilo empaque de supermercado
para productos de referencia y fallback visual cuando una foto externa no carga.
"""

from __future__ import annotations

from html import escape

_ART_SPECS = {
    "arroz": ("#1e3a8a", "#38bdf8", "ARROZ", "GRADO 1 · 1KG", "🌾"),
    "aceite": ("#713f12", "#facc15", "ACEITE", "MARAVILLA 1L", "🌻"),
    "leche": ("#075985", "#7dd3fc", "LECHE", "ENTERA · 1L", "🥛"),
    "pan": ("#7c2d12", "#fdba74", "PAN MOLDE", "BLANCO · 560G", "🍞"),
    "huevos": ("#78350f", "#fde68a", "HUEVOS", "12 UNIDADES", "🥚"),
    "fideos": ("#991b1b", "#fca5a5", "FIDEOS", "TALLARÍN 400G", "🍝"),
    "salsa": ("#7f1d1d", "#f87171", "SALSA", "TOMATE 200G", "🍅"),
    "azucar": ("#1e293b", "#e2e8f0", "AZÚCAR", "BLANCA · 1KG", "🧊"),
    "cafe": ("#451a03", "#d97706", "CAFÉ", "TRADICIÓN 170G", "☕"),
    "mantequilla": ("#854d0e", "#fef08a", "MANTEQUILLA", "CON SAL 250G", "🧈"),
    "queso": ("#a16207", "#fde047", "QUESO", "GAUDA 500G", "🧀"),
    "pollo": ("#7c2d12", "#fb923c", "POLLO", "TRUTRO · 1KG", "🍗"),
    "palta": ("#14532d", "#4ade80", "PALTA", "HASS · 1KG", "🥑"),
    "papel": ("#0f172a", "#93c5fd", "CONFORT", "4 ROLLOS", "🧻"),
    "detergente": ("#1d4ed8", "#60a5fa", "OMO MATIC", "LÍQUIDO 3L", "🫧"),
    "lavaloza": ("#065f46", "#34d399", "QUIX", "LIMÓN 750ML", "🍋"),
    "bebida": ("#991b1b", "#ef4444", "COCA-COLA", "ORIGINAL 1.5L", "🥤"),
    "carne": ("#7f1d1d", "#fb7185", "VACUNO", "SOBRECOSTILLA", "🥩"),
}


def render_product_svg(slug: str) -> str:
    clean = slug.replace(".svg", "").strip().lower()
    bg_dark, accent, title, subtitle, emoji = _ART_SPECS.get(
        clean, ("#0f172a", "#22d3ee", "OFERTA", "SUPERMERCADO", "🛒")
    )
    t_esc = escape(title)
    s_esc = escape(subtitle)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 180" width="220" height="180">
  <defs>
    <linearGradient id="g_{clean}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1220"/>
      <stop offset="55%" stop-color="{bg_dark}"/>
      <stop offset="100%" stop-color="#070b12"/>
    </linearGradient>
    <radialGradient id="glow_{clean}" cx="50%" cy="42%" r="48%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="220" height="180" rx="16" fill="url(#g_{clean})"/>
  <rect width="220" height="180" rx="16" fill="url(#glow_{clean})"/>
  <rect x="10" y="10" width="200" height="160" rx="12" fill="none" stroke="{accent}" stroke-opacity="0.28" stroke-width="1.2"/>
  <circle cx="110" cy="70" r="42" fill="#070b12" fill-opacity="0.55" stroke="{accent}" stroke-opacity="0.55" stroke-width="1.5"/>
  <text x="110" y="83" text-anchor="middle" font-size="40" font-family="Segoe UI Emoji, Apple Color Emoji, sans-serif">{emoji}</text>
  <rect x="28" y="122" width="164" height="36" rx="8" fill="#070b12" fill-opacity="0.72" stroke="{accent}" stroke-opacity="0.35" stroke-width="1"/>
  <text x="110" y="138" text-anchor="middle" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="13" font-weight="800" letter-spacing="0.8">{t_esc}</text>
  <text x="110" y="152" text-anchor="middle" fill="{accent}" font-family="Inter, Segoe UI, sans-serif" font-size="9.5" font-weight="600" letter-spacing="0.5">{s_esc}</text>
</svg>"""
