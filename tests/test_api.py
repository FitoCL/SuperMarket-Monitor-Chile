from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from adapters.base import calcular_precio_unidad
import app as main_app


def test_precio_unidad_parser():
    txt_kg, val_kg = calcular_precio_unidad("Arroz Tucapel 1 kg", 1390)
    assert val_kg == 1390.0
    assert "/ kg" in txt_kg

    txt_l, val_l = calcular_precio_unidad("Lavaloza Quix Limón 750 ml", 1890)
    assert val_l == 2520.0
    assert "/ L" in txt_l


def test_endpoints_and_csrf():
    with TestClient(main_app.app) as client:
        # Health & Vitrinas
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r_vit = client.get("/api/v1/vitrinas")
        assert r_vit.status_code == 200
        vit_data = r_vit.json()
        assert len(vit_data["destacados"]) >= 10
        assert len(vit_data["canastas_sugeridas"]) == 4

        # Home HTML & security headers
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "SuperMarket-Monitor" in r_home.text
        assert r_home.headers.get("x-frame-options") == "DENY"
        assert "default-src 'self'" in r_home.headers.get("content-security-policy", "")

        # SVG Art endpoint
        r_svg = client.get("/api/v1/art/arroz.svg")
        assert r_svg.status_code == 200
        assert "image/svg+xml" in r_svg.headers["content-type"]

        # CSRF block without token
        r_no_csrf = client.post("/api/v1/canasta/presupuesto", json={"presupuesto_objetivo": 50000})
        assert r_no_csrf.status_code == 403

        # CSRF pass with token
        headers = {"X-CSRF-Token": main_app.CSRF_TOKEN}
        r_ok = client.post(
            "/api/v1/canasta/presupuesto",
            json={"presupuesto_objetivo": 50000},
            headers=headers,
        )
        assert r_ok.status_code == 200
        assert r_ok.json()["presupuesto_objetivo"] == 50000

        # Canasta optimizer & Excel export
        r_canasta = client.get("/api/v1/canasta")
        assert r_canasta.status_code == 200
        c_data = r_canasta.json()
        assert c_data["total_compra_mixta"] > 0
        assert len(c_data["ranking_tiendas"]) == 5

        r_xlsx = client.get("/api/v1/canasta/exportar")
        assert r_xlsx.status_code == 200
        assert r_xlsx.content[:2] == b"PK"  # ZIP/XLSX signature

        # Historial endpoint
        r_hist = client.get("/api/v1/historial?nombre=Arroz")
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] > 0
