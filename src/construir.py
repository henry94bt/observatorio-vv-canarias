"""Modelo -> pruebas -> exportación.

python src/construir.py              todo; si falla una prueba no exporta nada
python src/construir.py --explorar   además imprime sql/exploracion/
"""
import csv
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
SQL = RAIZ / "sql"
EXPORTADO = RAIZ / "exportado"
API = "https://datos.canarias.es/api/estadisticas/statistical-resources/v1.0/datasets/ISTAC"
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
         "noviembre diciembre").split()


def leer(archivo):
    return archivo.read_text(encoding="utf-8")


def filas(con, sql):
    res = con.execute(sql)
    return [d[0] for d in res.description], res.fetchall()


def construir_modelo(con):
    for archivo in sorted((SQL / "modelo").glob("*.sql")):
        con.execute(leer(archivo))


def probar(con):
    """Una prueba pasa si su consulta no devuelve filas."""
    fallos = 0
    for archivo in sorted((SQL / "pruebas").glob("*.sql")):
        columnas, malas = filas(con, leer(archivo))
        print(f"{'FALLA' if malas else 'ok   '} {archivo.stem}")
        if malas:
            fallos += 1
            print("      " + " | ".join(columnas))
            for f in malas[:10]:
                print("      " + " | ".join(map(str, f)))
    return fallos


def explorar(con):
    for archivo in sorted((SQL / "exploracion").glob("*.sql")):
        for st in con.extract_statements(leer(archivo)):
            columnas, datos = filas(con, st)
            print("\n" + " | ".join(columnas))
            for f in datos:
                print(" | ".join("-" if x is None else str(x) for x in f))


def cabecera(sql):
    """Lee las etiquetas @ del .sql: la ficha vive junto a la consulta."""
    ficha = {"columnas": {}}
    for clave, resto in re.findall(r"^-- @(\w+)\s+(.+?)\s*$", sql, re.M):
        if clave == "columna":
            nombre, texto = resto.split(None, 1)
            ficha["columnas"][nombre] = texto
        else:
            ficha[clave] = resto
    return ficha


def mes_largo(d):
    return f"{MESES[d.month - 1]} de {d.year}"


def datos_fuente(con):
    vigentes = con.execute(
        "SELECT dataset, version, strftime(publicado AT TIME ZONE 'UTC', '%Y-%m-%d') "
        "FROM stg_manifiesto WHERE vigente ORDER BY dataset").fetchall()
    hasta = con.execute("SELECT hasta::DATE FROM parametros").fetchone()[0]
    actualizado = max(v[2] for v in vigentes)
    return {
        "organismo": "Instituto Canario de Estadística (ISTAC)",
        "estadistica": "Estadística Experimental de Vivienda Vacacional (operación C00065A)",
        "cita": ("Fuente: Instituto Canario de Estadística (ISTAC), Estadística Experimental de "
                 f"Vivienda Vacacional. Datos hasta {mes_largo(hasta)}, actualizados el "
                 f"{datetime.fromisoformat(actualizado):%d/%m/%Y}. Elaboración propia."),
        "cita_corta": f"Fuente: ISTAC, datos hasta {mes_largo(hasta)}. Elaboración propia.",
        "datos_hasta": f"{hasta:%Y-%m}",
        "actualizado_por_istac": actualizado,
        "condiciones_de_uso": "https://www.gobiernodecanarias.org/istac/aviso_legal.html",
        "datasets": [{"id": d, "version": v, "actualizado": a, "url": f"{API}/{d}/{v}"}
                     for d, v, a in vigentes],
    }


def avisos(con):
    fijos = [
        "«Disponible» es la vivienda reservada al menos una vez en el mes o en el anterior, "
        "no toda la anunciada.",
        "Importes en euros corrientes, sin descontar la inflación.",
        "Estadística experimental: el ISTAC puede revisar meses ya publicados.",
    ]
    # Solo los saltos que caen entre los dos periodos comparados: el aviso
    # desaparece solo cuando deja de afectar.
    en_ventana = con.execute(
        "SELECT aviso FROM ref_saltos, parametros "
        "WHERE mes > desde - INTERVAL 1 YEAR AND mes <= hasta ORDER BY mes, medida").fetchall()
    todos = con.execute("SELECT aviso FROM ref_saltos ORDER BY mes, medida").fetchall()
    return fijos, [a for a, in en_ventana], [a for a, in todos]


def escribir(ruta, texto):
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8", newline="\n")
    tmp.replace(ruta)


def exportar(con):
    EXPORTADO.mkdir(exist_ok=True)
    fuente = datos_fuente(con)
    fijos, en_ventana, todos = avisos(con)
    desde, hasta = con.execute("SELECT desde::DATE, hasta::DATE FROM parametros").fetchone()
    indice = []
    for archivo in sorted((SQL / "hallazgos").glob("*.sql")):
        sql = leer(archivo)
        ficha = cabecera(sql)
        columnas, datos = filas(con, sql)
        if list(ficha["columnas"]) != columnas:
            raise SystemExit(f"{archivo.name}: las @columna no coinciden con el SELECT")
        if not datos:
            raise SystemExit(f"{archivo.name}: sin filas, no se exporta")
        datos = [[x.isoformat() if isinstance(x, date) else x for x in f] for f in datos]

        if ficha["periodo"] == "serie":
            periodo = {"desde": datos[0][0][:7], "hasta": f"{hasta:%Y-%m}"}
        else:
            periodo = {"desde": f"{desde:%Y-%m}", "hasta": f"{hasta:%Y-%m}",
                       "comparado_con": [f"{desde.year - 1}-{desde:%m}", f"{hasta.year - 1}-{hasta:%m}"]}
        doc = {
            "id": archivo.stem, "titulo": ficha["titulo"], "pregunta": ficha["pregunta"],
            "periodo": periodo, "fuente": fuente,
            "avisos": fijos + (todos if ficha["periodo"] == "serie" else en_ventana),
            "columnas": ficha["columnas"],
        }
        lineas = ",\n".join("    " + json.dumps(dict(zip(columnas, f)), ensure_ascii=False) for f in datos)
        cuerpo = json.dumps(doc, ensure_ascii=False, indent=2)[:-2]
        escribir(EXPORTADO / f"{archivo.stem}.json", f'{cuerpo},\n  "datos": [\n{lineas}\n  ]\n}}\n')

        tmp = EXPORTADO / f"{archivo.stem}.csv.tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(columnas)
            # true/false y no True/False: que el CSV y el JSON digan lo mismo
            w.writerows([[str(x).lower() if isinstance(x, bool) else x for x in fila] for fila in datos])
        tmp.replace(EXPORTADO / f"{archivo.stem}.csv")
        indice.append({"id": archivo.stem, "titulo": ficha["titulo"], "filas": len(datos),
                       "csv": f"{archivo.stem}.csv", "json": f"{archivo.stem}.json"})
        print(f"exportado {archivo.stem}: {len(datos)} filas")
    escribir(EXPORTADO / "fuente.json", json.dumps(
        {**fuente, "archivos": indice}, ensure_ascii=False, indent=2) + "\n")


def main():
    con = duckdb.connect(str(RAIZ / "data" / "vv.duckdb"))
    con.execute(f"SET file_search_path = '{RAIZ.as_posix()}'")
    construir_modelo(con)
    if "--explorar" in sys.argv:
        explorar(con)
    fallos = probar(con)
    if fallos:
        raise SystemExit(f"{fallos} prueba(s) fallan: no se exporta nada")
    exportar(con)


if __name__ == "__main__":
    main()
