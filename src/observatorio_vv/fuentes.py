"""Qué se descarga, de dónde y con qué condiciones. Sin lógica."""

from dataclasses import dataclass

API_ISTAC = "https://datos.canarias.es/api/estadisticas/statistical-resources/v1.0/datasets/ISTAC"
API_CATALOGO = "https://datos.canarias.es/catalogos/general/api/3/action/package_show"

CONDICIONES_ISTAC = "https://www.gobiernodecanarias.org/istac/aviso_legal.html"
CONDICIONES_GOBCAN = "https://datos.canarias.es/portal/aviso-legal-y-condiciones-de-uso"


@dataclass(frozen=True)
class ConjuntoIstac:
    id: str
    version: str = "~latest"
    filtro: str = ""  # dimensión:valor, para no bajar desgloses que no se usan


VIVIENDA = ("C00065A_000061", "C00065A_000062")
POBLACION = ("C00025A_000002",)
PLAZAS = ("C00065A_000001", "C00065A_000002")  # hoteles y apartamentos

TOTAL_CATEGORIAS = "ALOJAMIENTO_TURISTICO_CATEGORIA:_T"

ISTAC = (
    ConjuntoIstac("C00065A_000061"),
    # 1.29 y 1.30 se guardan para medir la revisión que hizo el ISTAC de
    # mayo-agosto de 2026.
    ConjuntoIstac("C00065A_000061", "1.29"),
    ConjuntoIstac("C00065A_000061", "1.30"),
    ConjuntoIstac("C00065A_000062"),
    ConjuntoIstac("C00025A_000002"),
    ConjuntoIstac("C00065A_000001", filtro=TOTAL_CATEGORIAS),
    ConjuntoIstac("C00065A_000002", filtro=TOTAL_CATEGORIAS),
)

REGISTRO = "establecimientos-extrahoteleros-de-tipologia-vivienda-vacacional-inscritos-en-el-registro"
