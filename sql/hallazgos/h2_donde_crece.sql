-- @titulo   Dónde crece y dónde baja la vivienda vacacional, por municipios
-- @pregunta ¿Dónde volvió a crecer, y se gana más o solo hay más oferta?
-- @periodo  ventana
-- @columna  municipio_id                Código INE del municipio
-- @columna  municipio                   Nombre del municipio
-- @columna  isla                        Isla
-- @columna  viviendas_hace_1_anio       Media mensual de viviendas disponibles, un año antes
-- @columna  viviendas                   Media mensual de viviendas disponibles, periodo actual
-- @columna  saldo_viviendas             Diferencia entre las dos, en viviendas
-- @columna  var_viviendas_pct           Variación interanual de viviendas, en %
-- @columna  var_viviendas_anterior_pct  La misma variación, un año antes
-- @columna  volvio_a_crecer             true si crece ahora y había bajado el año anterior
-- @columna  var_ingresos_pct            Variación de los ingresos totales, en % (euros corrientes)
-- @columna  ingreso_vivienda_mes_eur    Ingreso medio por vivienda disponible y mes, en euros
-- @columna  var_ingreso_vivienda_pct    Variación del ingreso por vivienda, en %
-- @columna  situacion                   Cruce de oferta (crece o baja) e ingreso por vivienda (gana mas o gana menos)
-- @columna  tendencia_firme             true si el último mes por sí solo da el mismo signo en viviendas
SELECT
    c.territorio_id                            AS municipio_id,
    c.nombre                                   AS municipio,
    c.isla,
    round(c.viviendas_hace_1)::INTEGER         AS viviendas_hace_1_anio,
    round(c.viviendas)::INTEGER                AS viviendas,
    round(c.viviendas - c.viviendas_hace_1, 1) AS saldo_viviendas,
    round(c.var_viviendas, 1)                  AS var_viviendas_pct,
    round(c.var_viviendas_anterior, 1)         AS var_viviendas_anterior_pct,
    c.var_viviendas > 0 AND c.var_viviendas_anterior < 0 AS volvio_a_crecer,
    round(c.var_ingresos, 1)                   AS var_ingresos_pct,
    round(c.ingreso_viv_mes)::INTEGER          AS ingreso_vivienda_mes_eur,
    round(c.var_ingreso_viv, 1)                AS var_ingreso_vivienda_pct,
    CASE WHEN c.var_viviendas > 0 THEN 'crece' ELSE 'baja' END || ' y ' ||
    CASE WHEN c.var_ingreso_viv > 0 THEN 'gana mas' ELSE 'gana menos' END AS situacion,
    sign(c.var_viviendas) = sign(u.viviendas - v.viviendas) AS tendencia_firme
FROM v_comparativa AS c
CROSS JOIN parametros AS p
JOIN fct_vv_mensual AS u ON u.territorio_id = c.territorio_id AND u.mes = p.hasta
JOIN fct_vv_mensual AS v ON v.territorio_id = c.territorio_id AND v.mes = p.hasta - INTERVAL 12 MONTH
WHERE c.nivel = 'municipio'
ORDER BY c.viviendas - c.viviendas_hace_1 DESC, c.territorio_id;
