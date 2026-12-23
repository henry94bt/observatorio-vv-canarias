"""BRONZE: baja los originales sin tocarlos y anota de dónde sale cada uno.

El manifiesto guarda, por archivo: URL, versión, fecha de la fuente, fecha de
descarga, tamaño y huella SHA-256.
"""

import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from . import fuentes


def nueva_sesion():
    sesion = requests.Session()
    reintentos = Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    sesion.mount("https://", HTTPAdapter(max_retries=reintentos))
    return sesion


def pedir(sesion, url, **params):
    r = sesion.get(url, params=params, timeout=120)
    r.raise_for_status()
    return r


def texto_es(nombre):
    return next(t["value"] for t in nombre["text"] if t["lang"] == "es")


def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def guardar(ruta, contenido):
    """Escribe aparte y renombra: un corte no deja un original a medias."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_bytes(contenido)
    tmp.replace(ruta)


def filas_territorio(meta):
    """Municipio -> isla: la jerarquía viene en los metadatos, no en el CSV."""
    dim = next(d for d in meta["dimensions"]["dimension"] if d["id"] == "TERRITORIO")
    for v in dim["dimensionValues"]["value"]:
        padre = v.get("visualisationParent", "").rpartition(".")[2]
        yield [v["id"], texto_es(v["name"]), v["geographicGranularity"]["id"], padre]


def guardar_territorios(ruta, meta):
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["territorio_id", "nombre", "granularidad", "padre_id"])
        w.writerows(filas_territorio(meta))


def anotar(bronze, ruta, previo, **datos):
    """Entrada del manifiesto. Si el archivo ya estaba, conserva su fecha de descarga."""
    archivo = ruta.name
    sha = huella(ruta)
    antes = previo.get(archivo, {})
    if antes.get("sha256") == sha:
        descargado = antes["descargado_en"]
    else:
        descargado = datetime.fromtimestamp(ruta.stat().st_mtime, UTC).isoformat(timespec="seconds")
    return {
        **datos,
        "archivo": archivo,
        "carpeta": ruta.parent.relative_to(bronze).as_posix(),
        "descargado_en": descargado,
        "bytes": ruta.stat().st_size,
        "sha256": sha,
    }


def bajar_istac(sesion, bronze, previo, conjunto):
    base = f"{fuentes.API_ISTAC}/{conjunto.id}"
    vigente = conjunto.version == "~latest"
    # Se resuelve la versión primero y se baja esa, no "~latest" dos veces:
    # así el nombre del archivo siempre dice la verdad.
    try:
        r = pedir(sesion, f"{base}/{conjunto.version}.json", dim="TERRITORIO:ES70")
    except requests.HTTPError as e:
        # Las versiones viejas solo sirven para explorar: si el ISTAC las
        # retira, se sigue sin ellas. Si falla la vigente, se para.
        if not vigente and e.response.status_code == 404:
            print(f"AVISO: {conjunto.id} v{conjunto.version} ya no está; se omite")
            return None
        raise
    meta = r.json()["metadata"]
    v = meta["version"]
    url = f"{base}/{v}.csv" + (f"?dim={conjunto.filtro}" if conjunto.filtro else "")
    destino = bronze / "istac" / f"{conjunto.id}__v{v}.csv"
    if not destino.exists():  # una versión publicada no cambia
        guardar(destino, pedir(sesion, url).content)
    if conjunto.id == fuentes.VIVIENDA[0] and vigente:
        completo = pedir(sesion, f"{base}/{v}.json").json()["metadata"]
        guardar_territorios(bronze / "istac" / "territorios.csv", completo)
    print(f"{conjunto.id} v{v} -> {destino.name}")
    return anotar(
        bronze, destino, previo, fuente="istac", dataset=conjunto.id, version=v, vigente=vigente,
        publicado=meta["lastUpdate"], url=url, condiciones=fuentes.CONDICIONES_ISTAC,
    )  # fmt: skip


def recurso_csv(paquete):
    """El CSV de datos, no el del diccionario, que también es CSV."""
    csvs = [r for r in paquete["resources"] if r["format"].upper() == "CSV"]
    datos = [r for r in csvs if "diccionario" not in r["name"].lower()]
    if len(datos) != 1:
        raise ValueError(f"se esperaba un CSV de datos en el catálogo y hay {len(datos)}")
    return datos[0]


def bajar_registro(sesion, bronze, previo):
    """La fuente solo publica la foto de hoy: cada fecha se guarda en su archivo."""
    respuesta = pedir(sesion, fuentes.API_CATALOGO, id=fuentes.REGISTRO).json()
    recurso = recurso_csv(respuesta["result"])
    publicado = recurso["last_modified"][:19] + "+00:00"  # CKAN publica en UTC, sin decirlo
    dia = publicado[:10]
    destino = bronze / "registro" / f"registro_vivienda_vacacional__{dia}.csv"
    if not destino.exists():
        guardar(destino, pedir(sesion, recurso["url"]).content)
    print(f"registro {dia} -> {destino.name}")
    return anotar(
        bronze, destino, previo, fuente="registro", dataset=fuentes.REGISTRO, version=dia, vigente=True,
        publicado=publicado, url=recurso["url"], condiciones=fuentes.CONDICIONES_GOBCAN,
    )  # fmt: skip


def ingerir(raiz: Path):
    bronze = raiz / "data" / "bronze"
    ruta_manifiesto = bronze / "manifiesto.json"
    previo = {}
    if ruta_manifiesto.exists():
        previo = {e["archivo"]: e for e in json.loads(ruta_manifiesto.read_text(encoding="utf-8"))}
    sesion = nueva_sesion()
    entradas = [bajar_istac(sesion, bronze, previo, c) for c in fuentes.ISTAC]
    entradas.append(bajar_registro(sesion, bronze, previo))
    manifiesto = [e for e in entradas if e]
    guardar(ruta_manifiesto, json.dumps(manifiesto, indent=2, ensure_ascii=False).encode())
    return manifiesto
