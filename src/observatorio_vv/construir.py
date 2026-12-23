"""BRONZE -> SILVER -> GOLD -> pruebas. Si falla una prueba, no se exporta nada."""

import duckdb

CAPAS = ("silver", "gold")


class PruebasFallidas(Exception):
    pass


def leer(archivo):
    return archivo.read_text(encoding="utf-8")


def filas(con, sql):
    res = con.execute(sql)
    return [d[0] for d in res.description], res.fetchall()


def conectar(raiz, base=":memory:"):
    con = duckdb.connect(str(base))
    # Rutas absolutas: DuckDB busca las relativas primero en la carpeta de trabajo, y
    # lanzado desde otra carpeta leería otros archivos sin avisar.
    con.execute("SET VARIABLE raiz = ?", [raiz.resolve().as_posix()])
    con.execute("SET TimeZone = 'UTC'")  # que la fecha no dependa del equipo
    for capa in CAPAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {capa}")
    return con


def construir_capas(con, sql, capas=CAPAS):
    """Cada carpeta de sql/ crea sus tablas en el esquema del mismo nombre."""
    for capa in capas:
        con.execute(f"SET search_path = '{capa},silver'" if capa != "silver" else "SET search_path = 'silver'")
        for archivo in sorted((sql / capa).glob("*.sql")):
            con.execute(leer(archivo))


def probar(con, carpeta):
    """Una prueba pasa si su consulta no devuelve filas."""
    fallos = []
    for archivo in sorted(carpeta.glob("*.sql")):
        columnas, malas = filas(con, leer(archivo))
        print(f"{'FALLA' if malas else 'ok   '} {archivo.stem}")
        if malas:
            fallos.append(archivo.stem)
            print("      " + " | ".join(columnas))
            for f in malas[:10]:
                print("      " + " | ".join(map(str, f)))
    return fallos


def explorar(con, carpeta):
    for archivo in sorted(carpeta.glob("*.sql")):
        for st in con.extract_statements(leer(archivo)):
            columnas, datos = filas(con, st)
            print("\n" + " | ".join(columnas))
            for f in datos:
                print(" | ".join("-" if x is None else str(x) for x in f))
