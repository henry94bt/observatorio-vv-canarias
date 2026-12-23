import json

import pytest
import requests

from observatorio_vv import fuentes, ingesta


class Respuesta:
    def __init__(self, contenido, estado=200):
        self.content = contenido if isinstance(contenido, bytes) else json.dumps(contenido).encode()
        self.status_code = estado

    def json(self):
        return json.loads(self.content)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)


class SesionFalsa:
    def __init__(self, rutas):
        self.rutas, self.pedidas = rutas, []

    def get(self, url, params=None, timeout=None):
        self.pedidas.append(url)
        return self.rutas.get(url, Respuesta({}, 404))


BASE = f"{fuentes.API_ISTAC}/C00025A_000002"
META = Respuesta({"metadata": {"version": "1.5", "lastUpdate": "2026-12-10T13:19:25Z"}})


def recurso(nombre, formato="CSV", url="https://ejemplo.invalid/datos.csv"):
    return {"name": nombre, "format": formato, "url": url, "last_modified": "2026-12-23T01:50:53.155418"}


def test_una_version_ya_descargada_no_se_vuelve_a_pedir(tmp_path):
    sesion = SesionFalsa({f"{BASE}/~latest.json": META, f"{BASE}/1.5.csv": Respuesta(b"a,b\n1,2\n")})
    conjunto = fuentes.ConjuntoIstac("C00025A_000002")
    primera = ingesta.bajar_istac(sesion, tmp_path, {}, conjunto)
    primera["descargado_en"] = "2020-01-01T00:00:00+00:00"
    segunda = ingesta.bajar_istac(sesion, tmp_path, {primera["archivo"]: primera}, conjunto)
    assert sesion.pedidas.count(f"{BASE}/1.5.csv") == 1
    assert segunda == primera  # misma huella y misma fecha de descarga


def test_una_version_antigua_retirada_se_omite(tmp_path):
    assert ingesta.bajar_istac(SesionFalsa({}), tmp_path, {}, fuentes.ConjuntoIstac("C00025A_000002", "1.0")) is None


def test_si_falta_la_vigente_se_para(tmp_path):
    with pytest.raises(requests.HTTPError):
        ingesta.bajar_istac(SesionFalsa({}), tmp_path, {}, fuentes.ConjuntoIstac("C00025A_000002"))


def test_el_diccionario_no_se_confunde_con_los_datos():
    paquete = {"resources": [recurso("Diccionario de datos"), recurso("Registro (CSV)"), recurso("Registro", "JSON")]}
    assert ingesta.recurso_csv(paquete)["name"] == "Registro (CSV)"


def test_dos_csv_de_datos_es_un_error():
    with pytest.raises(ValueError, match="hay 2"):
        ingesta.recurso_csv({"resources": [recurso("2025"), recurso("2026")]})


def test_el_registro_se_guarda_con_su_fecha_y_su_huella(tmp_path):
    paquete = Respuesta({"result": {"resources": [recurso("Registro (CSV)")]}})
    sesion = SesionFalsa({fuentes.API_CATALOGO: paquete, "https://ejemplo.invalid/datos.csv": Respuesta(b"x\n")})
    entrada = ingesta.bajar_registro(sesion, tmp_path, {})
    archivo = tmp_path / "registro" / "registro_vivienda_vacacional__2026-12-23.csv"
    assert archivo.read_bytes() == b"x\n"
    assert entrada["sha256"] == ingesta.huella(archivo) and entrada["publicado"] == "2026-12-23T01:50:53+00:00"
