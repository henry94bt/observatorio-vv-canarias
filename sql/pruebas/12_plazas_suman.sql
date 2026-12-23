-- Las islas suman Canarias en cada tipo. Tres plazas de margen por el redondeo.
SELECT a.tipo, sum(a.plazas) FILTER (d.nivel = 'isla') AS islas, max(a.plazas) FILTER (d.nivel = 'canarias') AS canarias
FROM agg_plazas_12m AS a JOIN dim_territorio AS d USING (territorio_id)
GROUP BY a.tipo HAVING canarias IS NULL OR islas IS NULL OR abs(islas - canarias) > 3;
