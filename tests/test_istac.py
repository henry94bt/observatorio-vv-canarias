import pytest

from observatorio_vv import construir


def hallazgo(con, proyecto, nombre):
    columnas, datos = construir.filas(
        con, (proyecto.raiz / "sql" / "hallazgos" / f"{nombre}.sql").read_text(encoding="utf-8")
    )
    return [dict(zip(columnas, f, strict=True)) for f in datos]


def test_frontera_usa_el_codigo_de_hoy_y_no_el_de_1912(proyecto):
    con = proyecto.construir()
    assert con.execute("SELECT habitantes FROM poblacion WHERE territorio_id = '38013' ORDER BY anio").fetchall() == [
        (1000,),
        (1005,),
    ]


def test_un_mes_confidencial_deja_sin_media(proyecto):
    proyecto.plazas("C00065A_000001", {("35001", "2025-M06")})
    datos = (
        proyecto.construir().execute("SELECT territorio_id, plazas FROM agg_plazas_12m WHERE tipo = 'hotel'").fetchall()
    )
    assert "35001" not in dict(datos) and dict(datos)["35002"] == 100


def test_precio_y_noches_suman_la_variacion(proyecto):
    filas = hallazgo(proyecto.construir(), proyecto, "h3_precio_o_noches")
    assert filas
    for f in filas:
        assert f["aporte_precio_pp"] + f["aporte_noches_pp"] == pytest.approx(f["var_ingreso_vivienda_pct"], abs=0.06)


def test_los_ingresos_llegan_en_miles(proyecto):
    precio, adr = (
        proyecto.construir()
        .execute("SELECT eur_por_noche, adr_istac FROM fct_vv_mensual WHERE territorio_id = 'ES70' LIMIT 1")
        .fetchone()
    )
    assert precio == pytest.approx(adr)


def test_un_valor_no_numerico_rompe_la_carga(proyecto):
    ruta = proyecto.istac / "C00065A_000061__v1.0.csv"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace(",200,", ",doscientas,", 1), encoding="utf-8")
    with pytest.raises(Exception, match="doscientas"):
        proyecto.construir()


def test_la_comparativa_exige_el_periodo_exacto(proyecto):
    # Sin diciembre de 2024 no hay comparación con el año anterior: mejor nada que un dato falso.
    ruta = proyecto.istac / "C00065A_000061__v1.0.csv"
    lineas = [x for x in ruta.read_text(encoding="utf-8").splitlines() if "2024-M12" not in x]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    ruta = proyecto.istac / "C00065A_000062__v1.0.csv"
    lineas = [x for x in ruta.read_text(encoding="utf-8").splitlines() if "2024-M12" not in x]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    assert proyecto.construir().execute("SELECT count(*) FROM v_comparativa").fetchone() == (0,)


def test_las_vistas_de_gold_funcionan_sin_configurar_nada(proyecto):
    # Quien abra la base con otra herramienta no tiene el search_path del pipeline.
    con = proyecto.construir()
    con.execute("RESET search_path")
    vistas = con.execute("SELECT table_name FROM information_schema.views WHERE table_schema = 'gold'").fetchall()
    assert len(vistas) == 3
    for (vista,) in vistas:
        con.execute(f"SELECT count(*) FROM gold.{vista}").fetchone()
