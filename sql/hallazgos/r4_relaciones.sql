-- @titulo   Relación entre vivienda inscrita, población y plazas turísticas
-- @pregunta ¿Los municipios con más vivienda vacacional por habitante son también los más turísticos o los que más crecen?
-- @periodo  registro
-- @fuentes  registro poblacion plazas
-- @columna  comparacion          Con qué se compara la vivienda inscrita por 1.000 habitantes
-- @columna  municipios           Municipios con los dos datos
-- @columna  spearman             Correlación de rangos, de -1 a 1
-- @columna  cobertura            Qué municipios faltan y por qué
--
-- Spearman y no Pearson: hay municipios extremos que mandarían sobre el resto.
-- Es una asociación entre municipios. No dice que una cosa cause la otra.
WITH base AS (
    SELECT r.territorio_id, r.viviendas_por_1000_hab AS vv,
           1000 * (h.plazas + a.plazas) / r.habitantes AS plazas_hab,
           100 * (r.habitantes / b.habitantes - 1)     AS crecimiento
    FROM v_registro_actual AS r
    CROSS JOIN parametros_registro AS p
    LEFT JOIN agg_plazas_12m AS h ON h.territorio_id = r.territorio_id AND h.tipo = 'hotel'
    LEFT JOIN agg_plazas_12m AS a ON a.territorio_id = r.territorio_id AND a.tipo = 'apartamento'
    LEFT JOIN poblacion AS b ON b.territorio_id = r.territorio_id AND b.anio = p.anio_poblacion - 5
    WHERE r.nivel = 'municipio'
), largo AS (
    SELECT 1 AS n, 'plazas de hotel y apartamento por 1.000 habitantes' AS comparacion, vv, plazas_hab AS otro,
           'Solo municipios con dato en los dos tipos: faltan los poco turísticos y los confidenciales' AS cobertura
    FROM base WHERE plazas_hab IS NOT NULL
    UNION ALL
    SELECT 2, 'crecimiento de la población en cinco años, en %', vv, crecimiento, 'Los 88 municipios'
    FROM base WHERE crecimiento IS NOT NULL
), rangos AS (
    -- Rango medio en los empates.
    SELECT n, comparacion, cobertura,
           rank() OVER (PARTITION BY n ORDER BY vv)   + (count(*) OVER (PARTITION BY n, vv) - 1) / 2   AS rv,
           rank() OVER (PARTITION BY n ORDER BY otro) + (count(*) OVER (PARTITION BY n, otro) - 1) / 2 AS ro
    FROM largo
)
SELECT comparacion, count(*)::INTEGER AS municipios, round(corr(rv, ro), 2) AS spearman, any_value(cobertura) AS cobertura
FROM rangos GROUP BY n, comparacion ORDER BY n;
