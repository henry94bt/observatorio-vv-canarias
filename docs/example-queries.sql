-- Example queries. Build first, then:
--   python -c "import duckdb; print(duckdb.connect('data/vv.duckdb', read_only=True).sql(open('docs/example-queries.sql', encoding='utf-8').read().split(';')[0]))"

-- 1. Which municipalities have the most registered homes per 1,000 inhabitants?
SELECT nombre, isla, viviendas, round(viviendas_por_1000_hab, 1) AS per_1000
FROM gold.v_registro_actual
WHERE nivel = 'municipio'
ORDER BY per_1000 DESC
LIMIT 10;

-- 2. How many municipalities hold half of all registered homes?
WITH ranked AS (
    SELECT nombre, viviendas,
           sum(viviendas) OVER (ORDER BY viviendas DESC, nombre) / sum(viviendas) OVER () AS running_share
    FROM gold.v_registro_actual WHERE nivel = 'municipio'
)
SELECT count(*) FILTER (running_share < 0.5) + 1 AS municipalities FROM ranked;

-- 3. Year-on-year change in homes with recent bookings, by island.
SELECT d.nombre, a.mes, a.viviendas, round(100 * (a.viviendas / b.viviendas - 1), 1) AS yoy_pct
FROM gold.fct_vv_mensual AS a
JOIN gold.fct_vv_mensual AS b ON b.territorio_id = a.territorio_id AND b.mes = a.mes - INTERVAL 12 MONTH
JOIN gold.dim_territorio AS d ON d.territorio_id = a.territorio_id
WHERE d.nivel = 'isla' AND a.mes = (SELECT max(mes) FROM gold.fct_vv_mensual WHERE viviendas IS NOT NULL)
ORDER BY yoy_pct DESC;

-- 4. Where does the revenue go? Share of each island in the last 12 months.
SELECT d.nombre, round(sum(f.ingresos_eur) / 1e6, 1) AS million_eur,
       round(100 * sum(f.ingresos_eur) / sum(sum(f.ingresos_eur)) OVER (), 1) AS share_pct
FROM gold.fct_vv_mensual AS f JOIN gold.dim_territorio AS d USING (territorio_id)
WHERE d.nivel = 'isla'
  AND f.mes > (SELECT max(mes) FROM gold.fct_vv_mensual WHERE viviendas IS NOT NULL) - INTERVAL 12 MONTH
GROUP BY d.nombre ORDER BY million_eur DESC;
