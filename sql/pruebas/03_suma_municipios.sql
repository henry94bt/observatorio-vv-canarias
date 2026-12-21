-- Municipios + «Desconocido» = Canarias. En ingresos se tolera el redondeo.
SELECT mes,
       sum(viviendas) FILTER (nivel IN ('municipio', 'desconocido')) - sum(viviendas) FILTER (nivel = 'canarias') AS dif_viviendas,
       sum(ingresos_eur) FILTER (nivel IN ('municipio', 'desconocido')) - sum(ingresos_eur) FILTER (nivel = 'canarias') AS dif_eur
FROM fct_vv_mensual JOIN dim_territorio USING (territorio_id)
WHERE viviendas IS NOT NULL GROUP BY mes
HAVING abs(dif_viviendas) > 0 OR abs(dif_eur) > 1000;
