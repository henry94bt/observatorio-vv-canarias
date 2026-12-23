"""De gold a exportado/: un CSV y un JSON por consulta de sql/hallazgos/.

También guarda en historico/ la foto mensual del registro.
"""

import csv
import json
import re
from datetime import date, datetime

from . import fuentes
from .construir import filas, leer

MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


def cabecera(sql):
    """Lee las etiquetas @ del .sql: la ficha vive junto a la consulta."""
    ficha = {"columnas": {}, "fuentes": "vivienda"}
    for clave, resto in re.findall(r"^-- @(\w+)\s+(.+?)\s*$", sql, re.M):
        if clave == "columna":
            nombre, texto = resto.split(None, 1)
            ficha["columnas"][nombre] = texto
        else:
            ficha[clave] = resto
    ficha["fuentes"] = ficha["fuentes"].split()
    return ficha


def mes_largo(d):
    return f"{MESES[d.month - 1]} de {d.year}"


# ---------- fuentes y avisos ----------


def vigentes(con, ids):
    """[(dataset, versión, fecha de actualización)] de los conjuntos vigentes."""
    return con.execute(
        "SELECT dataset, version, strftime(publicado AT TIME ZONE 'UTC', '%Y-%m-%d') "
        "FROM stg_manifiesto WHERE vigente AND list_contains(?, dataset) ORDER BY dataset",
        [list(ids)],
    ).fetchall()


def conjuntos_istac(datos):
    return [{"id": d, "version": v, "actualizado": a, "url": f"{fuentes.API_ISTAC}/{d}/{v}"} for d, v, a in datos]


def fuente_vivienda(con):
    datos = vigentes(con, fuentes.VIVIENDA)
    hasta = con.execute("SELECT hasta::DATE FROM parametros").fetchone()[0]
    actualizado = max(v[2] for v in datos)
    return {
        "organismo": "Instituto Canario de Estadística (ISTAC)",
        "estadistica": "Estadística Experimental de Vivienda Vacacional (operación C00065A)",
        "cita": (
            "Fuente: Instituto Canario de Estadística (ISTAC), Estadística Experimental de "
            f"Vivienda Vacacional. Datos hasta {mes_largo(hasta)}, actualizados el "
            f"{datetime.fromisoformat(actualizado):%d/%m/%Y}. Elaboración propia."
        ),
        "cita_corta": f"Fuente: ISTAC, datos hasta {mes_largo(hasta)}. Elaboración propia.",
        "datos_hasta": f"{hasta:%Y-%m}",
        "actualizado_por_istac": actualizado,
        "condiciones_de_uso": fuentes.CONDICIONES_ISTAC,
        "datasets": conjuntos_istac(datos),
    }


def fuente_registro(con):
    fecha = con.execute("SELECT fecha FROM parametros_registro").fetchone()[0]
    return {
        "organismo": "Gobierno de Canarias, Consejería de Turismo y Empleo",
        "estadistica": "Registro General Turístico: viviendas vacacionales inscritas",
        "cita": f"Fuente: Gobierno de Canarias, Registro General Turístico, a {fecha:%d/%m/%Y}. Elaboración propia.",
        "datos_a": f"{fecha:%Y-%m-%d}",
        "condiciones_de_uso": fuentes.CONDICIONES_GOBCAN,
        "url": f"https://datos.canarias.es/catalogos/general/dataset/{fuentes.REGISTRO}",
    }


def fuente_istac(con, ids, estadistica, dato):
    datos = vigentes(con, ids)
    actualizado = datetime.fromisoformat(max(v[2] for v in datos))
    return {
        "organismo": "Instituto Canario de Estadística (ISTAC)",
        "estadistica": estadistica,
        "cita": f"Fuente: ISTAC, {estadistica}, {dato}, actualizado el {actualizado:%d/%m/%Y}. Elaboración propia.",
        "condiciones_de_uso": fuentes.CONDICIONES_ISTAC,
        "datasets": conjuntos_istac(datos),
    }


def todas_las_fuentes(con):
    anio = con.execute("SELECT anio_poblacion FROM parametros_registro").fetchone()[0]
    hasta = con.execute("SELECT max(hasta) FROM agg_plazas_12m").fetchone()[0]
    return {
        "vivienda": fuente_vivienda(con),
        "registro": fuente_registro(con),
        "poblacion": fuente_istac(con, fuentes.POBLACION, "Población según padrones", f"año {anio}"),
        "plazas": fuente_istac(
            con, fuentes.PLAZAS, "Encuesta de Alojamiento Turístico", f"media de 12 meses hasta {mes_largo(hasta)}"
        ),
    }


AVISOS_REGISTRO = [
    "«Inscrita» no es «disponible», «anunciada» ni «ocupada»: una vivienda puede estar en el registro y no alquilarse.",
    "El registro es la foto de un día y no trae fechas de alta: con una sola foto no se puede hablar de evolución.",
]
AVISOS_FUENTE = {
    "vivienda": "Las viviendas con reservas (ISTAC) y las inscritas (registro) son poblaciones distintas: "
    "su cociente no es una tasa de actividad.",
    "plazas": "Las plazas de vivienda vacacional son las declaradas; las de hoteles y apartamentos, solo las de "
    "establecimientos abiertos.",
}


def avisos_vivienda(con):
    fijos = [
        "«Disponible» es la vivienda reservada al menos una vez en el mes o en el anterior, no toda la anunciada.",
        "Importes en euros corrientes, sin descontar la inflación.",
        "Estadística experimental: el ISTAC puede revisar meses ya publicados.",
    ]
    # Solo los saltos que caen entre los dos periodos comparados: el aviso
    # desaparece solo cuando deja de afectar.
    en_ventana = con.execute(
        "SELECT aviso FROM ref_saltos, parametros "
        "WHERE mes > desde - INTERVAL 1 YEAR AND mes <= hasta ORDER BY mes, medida"
    ).fetchall()
    todos = con.execute("SELECT aviso FROM ref_saltos ORDER BY mes, medida").fetchall()
    return fijos, [a for (a,) in en_ventana], [a for (a,) in todos]


# ---------- escritura ----------


def escribir(ruta, texto):
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8", newline="\n")
    tmp.replace(ruta)


def escribir_csv(ruta, columnas, datos):
    tmp = ruta.with_name(ruta.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columnas)
        # true/false y no True/False: que el CSV y el JSON digan lo mismo
        w.writerows([[str(x).lower() if isinstance(x, bool) else x for x in fila] for fila in datos])
    tmp.replace(ruta)


def documento_json(ficha, columnas, datos):
    lineas = ",\n".join("    " + json.dumps(dict(zip(columnas, f, strict=True)), ensure_ascii=False) for f in datos)
    cuerpo = json.dumps(ficha, ensure_ascii=False, indent=2)[:-2]
    return f'{cuerpo},\n  "datos": [\n{lineas}\n  ]\n}}\n'


def periodo_y_avisos(con, ficha, datos, avisos):
    fijos, en_ventana, todos = avisos
    desde, hasta = con.execute("SELECT desde::DATE, hasta::DATE FROM parametros").fetchone()
    tipo = ficha["periodo"]
    if tipo == "serie":
        return {"desde": datos[0][0][:7], "hasta": f"{hasta:%Y-%m}"}, fijos + todos
    if tipo == "ventana":
        periodo = {
            "desde": f"{desde:%Y-%m}",
            "hasta": f"{hasta:%Y-%m}",
            "comparado_con": [f"{desde.year - 1}-{desde:%m}", f"{hasta.year - 1}-{hasta:%m}"],
        }
        return periodo, fijos + en_ventana
    if tipo == "registro":
        fecha = con.execute("SELECT fecha FROM parametros_registro").fetchone()[0]
        propios = [AVISOS_FUENTE[f] for f in ficha["fuentes"] if f in AVISOS_FUENTE]
        return {"fecha": f"{fecha:%Y-%m-%d}"}, AVISOS_REGISTRO + propios
    raise ValueError(f"@periodo desconocido: {tipo}")


def exportar(con, raiz):
    destino = raiz / "exportado"
    destino.mkdir(exist_ok=True)
    disponibles = todas_las_fuentes(con)
    avisos = avisos_vivienda(con)
    indice = []
    for archivo in sorted((raiz / "sql" / "hallazgos").glob("*.sql")):
        sql = leer(archivo)
        ficha = cabecera(sql)
        columnas, datos = filas(con, sql)
        if list(ficha["columnas"]) != columnas:
            raise ValueError(f"{archivo.name}: las @columna no coinciden con el SELECT")
        if not datos:
            raise ValueError(f"{archivo.name}: sin filas, no se exporta")
        datos = [[x.isoformat() if isinstance(x, date) else x for x in f] for f in datos]
        periodo, textos = periodo_y_avisos(con, ficha, datos, avisos)
        usadas = [disponibles[f] for f in ficha["fuentes"]]
        doc = {
            "id": archivo.stem,
            "titulo": ficha["titulo"],
            "pregunta": ficha["pregunta"],
            "periodo": periodo,
            # hbtdata.es lee "fuente" como objeto en las consultas de una sola fuente.
            **({"fuente": usadas[0]} if len(usadas) == 1 else {"fuentes": usadas}),
            "avisos": textos,
            "columnas": ficha["columnas"],
        }
        escribir(destino / f"{archivo.stem}.json", documento_json(doc, columnas, datos))
        escribir_csv(destino / f"{archivo.stem}.csv", columnas, datos)
        indice.append(
            {
                "id": archivo.stem,
                "titulo": ficha["titulo"],
                "filas": len(datos),
                "csv": f"{archivo.stem}.csv",
                "json": f"{archivo.stem}.json",
            }
        )
        print(f"exportado {archivo.stem}: {len(datos)} filas")
    ficha_fuente = {**disponibles["vivienda"], "archivos": indice}
    escribir(destino / "fuente.json", json.dumps(ficha_fuente, ensure_ascii=False, indent=2) + "\n")
    guardar_historico(con, raiz / "historico")


def guardar_historico(con, carpeta):
    """Va al final: una foto que no pasa las pruebas no entra en la serie."""
    for nombre, sql in (
        ("registro_municipio", "SELECT * FROM fct_registro_municipio ORDER BY fecha, municipio_id"),
        (
            "registro_procedencia",
            "SELECT fecha, strftime(publicado, '%Y-%m-%dT%H:%M:%SZ') AS publicado, "
            "strftime(descargado_en, '%Y-%m-%dT%H:%M:%SZ') AS descargado_en, sha256, filas_origen, viviendas, url "
            "FROM registro_procedencia ORDER BY fecha",
        ),
    ):
        columnas, datos = filas(con, sql)
        escribir_csv(carpeta / f"{nombre}.csv", columnas, datos)
