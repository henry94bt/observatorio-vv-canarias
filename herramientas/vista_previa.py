"""Vista previa local: exportado/*.json -> vista-previa/index.html (no se publica).

Uso: python herramientas/vista_previa.py [carpeta de fuentes woff2]
"""

import base64
import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FUENTES = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Documents/hbtdata/assets/fuentes"


def cargar(nombre):
    return json.loads((RAIZ / "exportado" / f"{nombre}.json").read_text(encoding="utf-8"))


def fuentes():
    css = ""
    for familia, archivo, peso in (
        ("Poppins", "poppins-latin-300-normal", 300),
        ("Poppins", "poppins-latin-500-normal", 500),
        ("JetBrains Mono", "jetbrains-mono-latin-400-normal", 400),
    ):
        f = FUENTES / f"{archivo}.woff2"
        if f.exists():  # sin la fuente, el navegador usa la del sistema
            b = base64.b64encode(f.read_bytes()).decode()
            css += f"@font-face{{font-family:'{familia}';font-weight:{peso};src:url(data:font/woff2;base64,{b})}}\n"
    return css


def municipios():
    """Los 88, también los que se quedan fuera del análisis: el buscador lo explica."""
    with (RAIZ / "data" / "bronze" / "istac" / "territorios.csv").open(encoding="utf-8") as f:
        t = list(csv.DictReader(f))
    islas = {x["territorio_id"]: x["nombre"] for x in t if x["granularidad"] == "ISLANDS"}
    return [
        {"id": x["territorio_id"], "nombre": x["nombre"], "isla": islas[x["padre_id"]]}
        for x in t
        if x["granularidad"] == "MUNICIPALITIES"
    ]


h1, h2, h3, cifras = map(cargar, ("h1_evolucion", "h2_donde_crece", "h3_precio_o_noches", "cifras_clave"))
datos = {
    "h1": h1["datos"],
    "h2": h2["datos"],
    "h3": h3["datos"],
    "cifras": cifras["datos"],
    "fuente": h2["fuente"],
    "periodo": h2["periodo"],
    "avisos": h1["avisos"],
    "municipios": municipios(),
}
html = (RAIZ / "herramientas" / "plantilla_vista.html").read_text(encoding="utf-8")
html = html.replace("/*FUENTES*/", fuentes()).replace(
    "/*DATOS*/", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
)
destino = RAIZ / "vista-previa" / "index.html"
destino.parent.mkdir(exist_ok=True)
destino.write_text(html, encoding="utf-8")
print(destino)
