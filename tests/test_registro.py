from conftest import vivienda

from observatorio_vv import construir, exportar


def prueba(con, proyecto, nombre):
    return construir.filas(con, (proyecto.raiz / "sql" / "pruebas" / f"{nombre}.sql").read_text(encoding="utf-8"))[1]


def test_un_identificador_repetido_cuenta_una_vez(proyecto):
    proyecto.registro("2026-01-10", [vivienda("VV-35-1-0000001"), vivienda("VV-35-1-0000001", calle="Calle 2")])
    con = proyecto.construir()
    assert con.execute("SELECT count(*) FROM registro_vivienda").fetchone() == (1,)


def test_los_identificadores_cortados_no_se_funden(proyecto):
    # «VV-35-1-» llega cortado: dos casas distintas comparten el mismo texto.
    proyecto.registro("2026-01-10", [vivienda("VV-35-1-"), vivienda("VV-35-1-", calle="Calle 2")])
    con = proyecto.construir()
    assert con.execute("SELECT count(*) FROM registro_vivienda WHERE NOT id_valido").fetchone() == (2,)


def test_municipio_por_nombre_sin_tildes_y_por_alias(proyecto):
    proyecto.registro(
        "2026-01-10",
        [
            vivienda("VV-35-1-0000001", "ALFA"),
            vivienda("VV-35-1-0000002", "Beta Tirajana"),
            vivienda("A-38-1-0000003", "Frontera", "Dos"),
        ],
    )
    con = proyecto.construir()
    ids = con.execute("SELECT municipio_id FROM registro_vivienda ORDER BY municipio_id").fetchall()
    assert ids == [("35001",), ("35002",), ("38013",)]
    assert prueba(con, proyecto, "08_registro_municipios") == []


def test_un_municipio_desconocido_para_la_construccion(proyecto):
    proyecto.registro("2026-01-10", [vivienda("VV-35-1-0000001", "Atlántida")])
    assert prueba(proyecto.construir(), proyecto, "08_registro_municipios") == [("sin municipio", "Atlántida", 1)]


def test_cero_cero_no_es_una_coordenada(proyecto):
    proyecto.registro(
        "2026-01-10",
        [
            vivienda("VV-35-1-0000001", lon=0, lat=0),
            vivienda("VV-35-1-0000002", lon=-13872),
            vivienda("VV-35-1-0000003"),
        ],
    )
    datos = dict(
        proyecto.construir().execute("SELECT coordenadas, count(*) FROM registro_vivienda GROUP BY 1").fetchall()
    )
    assert datos == {"sin coordenadas": 1, "fuera de Canarias": 1, "correctas": 1}


def test_ni_nombre_ni_direccion_pasan_de_bronze(proyecto):
    columnas = {
        c for (c,) in proyecto.construir().execute("SELECT column_name FROM information_schema.columns").fetchall()
    }
    assert not {c for c in columnas if "direccion" in c or "comercial" in c or c in ("latitud", "longitud")}


def test_la_primera_foto_del_mes_no_cambia_y_la_del_siguiente_se_suma(proyecto):
    def foto(con):
        exportar.guardar_historico(con, proyecto.raiz / "historico")
        con.close()

    foto(proyecto.construir())
    proyecto.registro("2026-01-25", [vivienda("VV-35-1-0000001"), vivienda("VV-35-1-0000002")])
    foto(proyecto.construir())
    proyecto.registro("2026-02-10", [vivienda(f"VV-35-1-000000{i}") for i in range(3)])
    con = proyecto.construir()
    serie = con.execute("SELECT fecha::VARCHAR, viviendas FROM fct_registro_municipio ORDER BY fecha").fetchall()
    assert serie == [("2026-01-10", 1), ("2026-02-10", 3)]
    # Triplicar el registro en un mes huele a descarga rota.
    assert [m for m, _ in prueba(con, proyecto, "10_registro_plausible")] == ["salto en 2026-02-10"]


def test_por_mil_habitantes_y_niveles(proyecto):
    proyecto.registro("2026-01-10", [vivienda("VV-35-1-0000001"), vivienda("VV-35-1-0000002", "Beta de Tirajana")])
    filas = (
        proyecto.construir()
        .execute("""SELECT nivel, viviendas, round(viviendas_por_1000_hab, 3) FROM v_registro_actual
                    WHERE nivel <> 'municipio' ORDER BY nivel""")
        .fetchall()
    )
    # La isla de mentira no tiene población: nulo, no cero.
    assert filas == [("canarias", 2, round(2000 / 3505, 3)), ("isla", 2, None)]
