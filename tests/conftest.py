"""Un archipiélago de mentira: dos islas y tres municipios, con los formatos reales.

Los números son sintéticos y solo sirven para probar el código. Nada de aquí se
exporta ni aparece en los resultados del proyecto.
"""

import csv
import json
import shutil
from pathlib import Path

import pytest

from observatorio_vv import construir

RAIZ = Path(__file__).resolve().parents[1]
MESES = [f"{a}-M{m:02d}" for a in (2023, 2024, 2025) for m in range(1, 13)]
MUNICIPIOS = {"35001": ("Alfa", "ES1"), "35002": ("Beta de Tirajana", "ES1"), "38013": ("Frontera", "ES2")}
CABECERA_REGISTRO = (
    "establecimiento_id;establecimiento_nombre_comercial;establecimiento_modalidad;establecimiento_tipologia;"
    "establecimiento_clasificacion;direccion;direccion_isla_nombre;direccion_provincia_nombre;"
    "direccion_municipio_nombre;direccion_localidad_nombre;direccion_codigo_postal;"
    "numero_dormitorios_individuales_explotacion;numero_dormitorios_dobles_explotacion;plazas;longitud;latitud"
)


def escribir_csv(ruta, columnas, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columnas)
        w.writerows(filas)


def vivienda(id_, municipio="Alfa", isla="Uno", plazas=4, calle="Calle 1", lon=-15.5, lat=28.0, localidad="Centro"):
    tipo = "Casa;Extrahotelera;Vivienda Vacacional;Categoria Unica"
    return f"{id_};{tipo};{calle};{isla};P;{municipio};{localidad};35000;0;2;{plazas};{lon};{lat}"


class Proyecto:
    """Carpeta temporal con bronze, referencia, histórico y el sql/ de verdad."""

    def __init__(self, raiz):
        self.raiz = raiz
        self.istac = raiz / "data" / "bronze" / "istac"
        self.manifiesto = []
        shutil.copytree(RAIZ / "sql", raiz / "sql")
        escribir_csv(raiz / "referencia" / "saltos_conocidos.csv", ["mes", "medida", "aviso"], [])
        escribir_csv(
            raiz / "referencia" / "alias_municipios.csv",
            ["nombre_registro", "municipio_id"],
            [["Beta Tirajana", "35002"]],
        )
        escribir_csv(
            raiz / "historico" / "registro_municipio.csv", ["fecha", "municipio_id", "viviendas", "plazas"], []
        )
        columnas = ["fecha", "publicado", "descargado_en", "sha256", "filas_origen", "viviendas", "url"]
        escribir_csv(raiz / "historico" / "registro_procedencia.csv", columnas, [])
        self._istac()
        self.registro("2026-01-10", [vivienda("VV-35-1-0000001")])

    def _anotar(self, fuente, dataset, version, archivo, publicado):
        self.manifiesto = [m for m in self.manifiesto if m["dataset"] != dataset]
        self.manifiesto.append(
            {"fuente": fuente, "dataset": dataset, "version": version, "vigente": True, "publicado": publicado,
             "archivo": archivo, "descargado_en": publicado, "url": "https://ejemplo.invalid", "sha256": "0" * 64,
             "condiciones": ""}
        )  # fmt: skip
        ruta = self.raiz / "data" / "bronze" / "manifiesto.json"
        ruta.write_text(json.dumps(self.manifiesto), encoding="utf-8")

    def _dataset(self, dataset, columnas, filas):
        archivo = f"{dataset}__v1.0.csv"
        escribir_csv(self.istac / archivo, columnas, filas)
        self._anotar("istac", dataset, "1.0", archivo, "2026-01-05T00:00:00Z")

    def _istac(self):
        territorios = [
            ["ES70", "Canarias", "REGIONS", ""],
            ["ES1", "Uno", "ISLANDS", "ES70"],
            ["ES2", "Dos", "ISLANDS", "ES70"],
        ]
        territorios += [[c, n, "MUNICIPALITIES", isla] for c, (n, isla) in MUNICIPIOS.items()]
        escribir_csv(
            self.istac / "territorios.csv", ["territorio_id", "nombre", "granularidad", "padre_id"], territorios
        )

        columnas = ["TERRITORIO_CODE", "TIME_PERIOD_CODE", "INTERVALOS_PLAZAS_CODE", "MEDIDAS_CODE", "OBS_VALUE",
                    "CONFIDENCIALIDAD_OBSERVACION#es", "ESTADO_OBSERVACION#es"]  # fmt: skip
        base, adr = [], []
        for i, t in enumerate([t[0] for t in territorios]):
            for n, mes in enumerate(MESES):
                viv, noches = 200 + 10 * i + n, 2000 + 50 * n + 100 * i
                medidas = {
                    "VIVIENDAS_VACACIONALES_DISPONIBLES": viv, "VIVIENDAS_VACACIONALES_RESERVADAS": viv - 20,
                    "PLAZAS_DISPONIBLES": viv * 4, "DIAS_RESERVADOS": noches,
                    "INGRESOS_TOTALES": noches * (90 + n + i) / 1000, "ESTANCIA_MEDIA_VIVIENDA_VACACIONAL": 5,
                    "TASA_VIVIENDA_RESERVADA": 90, "MEDIA_DIAS_RESERVADOS_VIVIENDA_VACACIONAL": noches / viv,
                }  # fmt: skip
                base += [[t, mes, "_T", k, v, None, None] for k, v in medidas.items()]
                adr.append([t, mes, "_T", "ADR", 90 + n + i, None, None])
        self._dataset("C00065A_000061", columnas, base)
        self._dataset("C00065A_000062", columnas, adr)

        poblacion = [["ES70", "POBLACION", a, 3500 + a - 2020] for a in (2020, 2025)]
        for c in ("35001", "35002", "38013_2007"):
            poblacion += [[c, "POBLACION", a, 1000 + a - 2020] for a in (2020, 2025)]
        poblacion.append(["38013_1912", "POBLACION", 2020, 999_999])
        self._dataset("C00025A_000002", ["TERRITORIO_CODE", "MEDIDAS_CODE", "TIME_PERIOD_CODE", "OBS_VALUE"], poblacion)
        for dataset in ("C00065A_000001", "C00065A_000002"):
            self.plazas(dataset, {})

    def plazas(self, dataset, sin_dato):
        """sin_dato: {(territorio, mes)} que llegan como confidenciales."""
        columnas = ["TIME_PERIOD_CODE", "TERRITORIO_CODE", "MEDIDAS_CODE", "ALOJAMIENTO_TURISTICO_CATEGORIA_CODE",
                    "OBS_VALUE", "CONFIDENCIALIDAD_OBSERVACION#es"]  # fmt: skip
        filas = []
        for t in ("ES70", "ES1", "ES2", "35001", "35002", "38013_2007"):
            for mes in MESES:
                oculto = (t, mes) in sin_dato
                filas.append([mes, t, "PLAZAS", "_T", None if oculto else 100, "Confidencial" if oculto else None])
        self._dataset(dataset, columnas, filas)

    def registro(self, dia, lineas):
        archivo = f"registro_vivienda_vacacional__{dia}.csv"
        ruta = self.raiz / "data" / "bronze" / "registro" / archivo
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("\n".join([CABECERA_REGISTRO, *lineas]) + "\n", encoding="utf-8")
        self._anotar("registro", "registro", dia, archivo, f"{dia}T01:00:00+00:00")

    def construir(self):
        con = construir.conectar(self.raiz)
        construir.construir_capas(con, self.raiz / "sql")
        return con


@pytest.fixture
def proyecto(tmp_path):
    return Proyecto(tmp_path)
