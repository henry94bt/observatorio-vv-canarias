-- Cada mes desde 2019 trae Canarias, las 7 islas y los 88 municipios, con dato.
WITH meses AS (SELECT unnest(generate_series(DATE '2019-01-01', (SELECT hasta FROM parametros)::DATE, INTERVAL 1 MONTH))::DATE AS mes)
SELECT m.mes, count(*) FILTER (d.nivel = 'canarias') AS canarias,
       count(*) FILTER (d.nivel = 'isla') AS islas, count(*) FILTER (d.nivel = 'municipio') AS municipios
FROM meses m
LEFT JOIN fct_vv_mensual f ON f.mes = m.mes AND f.viviendas IS NOT NULL
      AND f.noches IS NOT NULL AND f.ingresos_eur IS NOT NULL AND f.adr_istac IS NOT NULL
LEFT JOIN dim_territorio d ON d.territorio_id = f.territorio_id
GROUP BY m.mes
HAVING canarias <> 1 OR islas <> 7 OR municipios <> 88;
