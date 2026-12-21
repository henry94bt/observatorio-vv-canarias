-- @titulo   Viviendas vacacionales disponibles y variación interanual
-- @pregunta ¿Volvió a crecer la vivienda vacacional en Canarias?
-- @periodo  serie
-- @columna  mes                   Primer día del mes de referencia
-- @columna  nivel                 canarias o isla
-- @columna  territorio            Nombre del territorio
-- @columna  viviendas             Viviendas reservadas al menos una vez en el mes o en el anterior
-- @columna  viviendas_hace_1_anio Las mismas, doce meses antes
-- @columna  var_interanual_pct    Variación interanual, en %
-- @columna  ingresos_eur          Ingresos totales del mes, en euros corrientes
-- @columna  salto_en              Medidas con un salto anómalo ese mes; vacío si no hay
SELECT
    f.mes,
    d.nivel,
    d.nombre                                         AS territorio,
    f.viviendas::INTEGER                             AS viviendas,
    p.viviendas::INTEGER                             AS viviendas_hace_1_anio,
    round(100 * (f.viviendas / p.viviendas - 1), 1)  AS var_interanual_pct,
    round(f.ingresos_eur)::BIGINT                    AS ingresos_eur,
    s.medidas                                        AS salto_en
FROM fct_vv_mensual AS f
JOIN dim_territorio AS d USING (territorio_id)
-- LEFT: 2019 no tiene año anterior, pero tiene que salir en la serie.
LEFT JOIN fct_vv_mensual AS p
       ON p.territorio_id = f.territorio_id AND p.mes = f.mes - INTERVAL 12 MONTH
LEFT JOIN (SELECT mes, string_agg(medida, '+' ORDER BY medida) AS medidas
           FROM ref_saltos GROUP BY mes) AS s ON s.mes = f.mes
WHERE d.nivel IN ('canarias', 'isla') AND f.viviendas IS NOT NULL
ORDER BY d.nivel, d.nombre, f.mes;
