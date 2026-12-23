import csv
import json

import pytest

from observatorio_vv import cli, construir, exportar
from observatorio_vv.cli import RAIZ

EXPORTADO = RAIZ / "exportado"


def test_cabecera():
    ficha = exportar.cabecera(
        "-- @titulo  Uno\n-- @fuentes registro plazas\n-- @columna  a  Texto con  espacios\nSELECT 1 AS a"
    )
    assert ficha == {"titulo": "Uno", "fuentes": ["registro", "plazas"], "columnas": {"a": "Texto con  espacios"}}


def test_si_falla_una_prueba_no_se_escribe_nada(proyecto):
    # Con tres municipios fallan las pruebas que exigen 88.
    antes = (proyecto.raiz / "historico" / "registro_municipio.csv").read_bytes()
    with pytest.raises(construir.PruebasFallidas, match="02_territorios_completos"):
        cli.ejecutar_construccion(proyecto.raiz)
    assert not (proyecto.raiz / "exportado").exists()
    assert (proyecto.raiz / "historico" / "registro_municipio.csv").read_bytes() == antes


def test_una_columna_sin_describir_no_se_exporta(proyecto):
    ruta = proyecto.raiz / "sql" / "hallazgos" / "r3_plazas_por_isla.sql"
    ruta.write_text(
        ruta.read_text(encoding="utf-8").replace("-- @columna  plazas_hotel", "-- plazas_hotel"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="@columna"):
        exportar.exportar(proyecto.construir(), proyecto.raiz)


def test_una_consulta_de_varias_fuentes_las_cita_todas(proyecto):
    exportar.exportar(proyecto.construir(), proyecto.raiz)
    doc = json.loads((proyecto.raiz / "exportado" / "r3_plazas_por_isla.json").read_text(encoding="utf-8"))
    assert [f["organismo"][:8] for f in doc["fuentes"]] == ["Gobierno", "Institut"]
    assert any("Inscrita" in a for a in doc["avisos"])


# ---------- lo que está publicado en el repositorio ----------


@pytest.mark.parametrize("ruta", sorted(EXPORTADO.glob("*.csv")), ids=lambda r: r.stem)
def test_csv_y_json_dicen_lo_mismo(ruta):
    with ruta.open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    doc = json.loads(ruta.with_suffix(".json").read_text(encoding="utf-8"))
    assert len(filas) == len(doc["datos"]) and list(filas[0]) == list(doc["columnas"])


def test_municipios_islas_y_canarias_suman_lo_mismo():
    def leer(nombre):
        return json.loads((EXPORTADO / f"{nombre}.json").read_text(encoding="utf-8"))["datos"]

    municipios, zonas = leer("r1_registro_municipios"), leer("r2_concentracion")
    total = next(f["inscritas"] for f in zonas if f["nivel"] == "canarias")
    assert sum(f["inscritas"] for f in municipios) == total
    assert sum(f["inscritas"] for f in zonas if f["nivel"] == "isla") == total
