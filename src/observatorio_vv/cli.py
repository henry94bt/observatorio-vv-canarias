"""Línea de órdenes: python -m observatorio_vv {ingesta,construir,todo}."""

import argparse
from pathlib import Path

from . import construir, exportar, ingesta

RAIZ = Path(__file__).resolve().parents[2]


def ejecutar_construccion(raiz=RAIZ, explorar=False):
    sql = raiz / "sql"
    (raiz / "data").mkdir(exist_ok=True)
    con = construir.conectar(raiz, raiz / "data" / "vv.duckdb")
    try:
        construir.construir_capas(con, sql)
        if explorar:
            construir.explorar(con, sql / "exploracion")
        fallos = construir.probar(con, sql / "pruebas")
        if fallos:
            raise construir.PruebasFallidas(", ".join(fallos))
        exportar.exportar(con, raiz)
    finally:
        con.close()


def main(argv=None):
    p = argparse.ArgumentParser(prog="observatorio_vv", description=__doc__)
    ordenes = p.add_subparsers(dest="orden", required=True)
    ordenes.add_parser("ingesta", help="baja los originales a data/bronze")
    for nombre, ayuda in (("construir", "silver, gold, pruebas y exportación"), ("todo", "ingesta y construir")):
        ordenes.add_parser(nombre, help=ayuda).add_argument(
            "--explorar", action="store_true", help="imprime además sql/exploracion"
        )
    a = p.parse_args(argv)
    if a.orden in ("ingesta", "todo"):
        ingesta.ingerir(RAIZ)
    if a.orden in ("construir", "todo"):
        try:
            ejecutar_construccion(explorar=a.explorar)
        except construir.PruebasFallidas as e:
            raise SystemExit(f"Pruebas que fallan: {e}. No se exporta nada.") from None
