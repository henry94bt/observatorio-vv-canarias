"""Descarga de la API del ISTAC a data/raw/, un CSV por dataset y versión.

Uso: python src/ingesta.py
"""
import csv
import json
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

BASE = "https://datos.canarias.es/api/estadisticas/statistical-resources/v1.0/datasets/ISTAC"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

# ~latest = versión vigente. 1.29 y 1.30 se guardan para medir la revisión que
# hizo el ISTAC de mayo-agosto de 2026.
DESCARGAS = [
    ("C00065A_000061", "~latest"),
    ("C00065A_000061", "1.29"),
    ("C00065A_000061", "1.30"),
    ("C00065A_000062", "~latest"),
]


SESION = requests.Session()
SESION.mount("https://", HTTPAdapter(max_retries=Retry(
    total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])))


def pedir(url, **params):
    r = SESION.get(url, params=params, timeout=120)
    r.raise_for_status()
    return r


def texto_es(nombre):
    return next(t["value"] for t in nombre["text"] if t["lang"] == "es")


def guardar_territorios(meta):
    """Municipio -> isla: la jerarquía viene en los metadatos, no en el CSV."""
    dim = next(d for d in meta["dimensions"]["dimension"] if d["id"] == "TERRITORIO")
    with open(RAW / "territorios.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["territorio_id", "nombre", "granularidad", "padre_id"])
        for v in dim["dimensionValues"]["value"]:
            padre = v.get("visualisationParent", "").rpartition(".")[2]
            w.writerow([v["id"], texto_es(v["name"]), v["geographicGranularity"]["id"], padre])


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    manifiesto = []
    for dataset, version in DESCARGAS:
        # Se resuelve la versión primero y se baja esa, no "~latest" dos veces:
        # así el nombre del archivo siempre dice la verdad.
        try:
            meta = pedir(f"{BASE}/{dataset}/{version}.json", dim="TERRITORIO:ES70").json()["metadata"]
        except requests.HTTPError as e:
            # Las versiones viejas solo sirven para explorar: si el ISTAC las
            # retira, se sigue sin ellas. Si falla la vigente, se para.
            if version != "~latest" and e.response.status_code == 404:
                print(f"AVISO: {dataset} v{version} ya no está; se omite")
                continue
            raise
        v = meta["version"]
        destino = RAW / f"{dataset}__v{v}.csv"
        if not destino.exists():  # una versión publicada no cambia
            tmp = destino.with_suffix(".tmp")
            tmp.write_bytes(pedir(f"{BASE}/{dataset}/{v}.csv").content)
            tmp.replace(destino)
        if dataset == "C00065A_000061" and version == "~latest":
            guardar_territorios(pedir(f"{BASE}/{dataset}/{v}.json").json()["metadata"])
        manifiesto.append({
            "dataset": dataset, "version": v, "vigente": version == "~latest",
            "publicado": meta["lastUpdate"], "archivo": destino.name,
        })
        print(f"{dataset} v{v} -> {destino.name}")
    (RAW / "manifiesto.json").write_text(json.dumps(manifiesto, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
