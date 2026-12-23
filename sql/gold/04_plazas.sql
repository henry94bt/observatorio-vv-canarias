-- GOLD: plazas en hoteles y apartamentos abiertos, media de los últimos 12 meses.
-- Media y no último mes: hay establecimientos que cierran por temporada.
-- HAVING: si falta un mes o es confidencial, no hay media. Nunca a medias.
CREATE OR REPLACE TABLE agg_plazas_12m AS
WITH ventana AS (SELECT max(mes) AS hasta FROM plazas_turisticas WHERE plazas IS NOT NULL)
SELECT territorio_id, tipo, any_value(v.hasta) AS hasta, avg(plazas) AS plazas
FROM plazas_turisticas AS t CROSS JOIN ventana AS v
WHERE t.mes > v.hasta - INTERVAL 12 MONTH AND t.mes <= v.hasta
GROUP BY territorio_id, tipo
HAVING count(plazas) = 12;
