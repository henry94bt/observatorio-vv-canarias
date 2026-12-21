-- CALIDAD: cada consulta responde a una pregunta concreta.

-- 1. ¿Es única la clave? (0 = bien)
SELECT count(*) AS claves_duplicadas FROM (
    SELECT 1 FROM stg_observaciones
    GROUP BY dataset, version, territorio_id, mes, intervalo_plazas, medida
    HAVING count(*) > 1);

-- 2. Cobertura y nulos por medida
SELECT medida, count(*) AS celdas, count(valor) AS con_dato,
       count(*) FILTER (valor IS NULL AND mes <  DATE '2019-01-01') AS nulos_antes_2019,
       count(*) FILTER (valor IS NULL AND mes >= DATE '2019-01-01') AS nulos_desde_2019,
       min(mes) FILTER (valor IS NOT NULL) AS desde, max(mes) FILTER (valor IS NOT NULL) AS hasta
FROM stg_observaciones WHERE vigente AND intervalo_plazas = '_T'
GROUP BY medida ORDER BY medida;

-- 3. ¿Falta algún municipio? (Canarias tiene 88)
SELECT d.nivel, count(DISTINCT d.territorio_id) AS territorios,
       count(DISTINCT f.territorio_id) AS con_dato_ultimo_mes
FROM dim_territorio d
LEFT JOIN fct_vv_mensual f ON f.territorio_id = d.territorio_id
     AND f.mes = (SELECT max(mes) FROM fct_vv_mensual)
GROUP BY d.nivel ORDER BY 2;

-- 4. ¿Hay algo marcado como confidencial o provisional?
SELECT count(confidencialidad) AS marcadas_confidenciales, count(estado) AS con_estado
FROM stg_observaciones WHERE vigente;

-- 5. Municipios pequeños: sin secreto estadístico, el riesgo es el ruido
SELECT count(*) FILTER (viviendas < 10) AS menos_de_10, count(*) FILTER (viviendas < 100) AS menos_de_100,
       count(*) AS municipios,
       round(100 * sum(viviendas) FILTER (viviendas >= 100) / sum(viviendas), 1) AS pct_viviendas_en_los_de_100
FROM fct_vv_mensual JOIN dim_territorio USING (territorio_id)
WHERE nivel = 'municipio' AND mes = (SELECT max(mes) FROM fct_vv_mensual);

-- 6. ¿Hay ceros? ¿De quién?
SELECT nombre, count(*) AS meses_a_cero, min(mes) AS primero, max(mes) AS ultimo
FROM fct_vv_mensual JOIN dim_territorio USING (territorio_id)
WHERE viviendas = 0 OR noches = 0 GROUP BY nombre ORDER BY 2 DESC;

-- 7. ¿Suman los municipios (más «Desconocido») el total de Canarias?
WITH s AS (
    SELECT mes, sum(viviendas) FILTER (nivel IN ('municipio','desconocido')) AS mun,
           sum(viviendas) FILTER (nivel = 'canarias') AS can,
           sum(ingresos_eur) FILTER (nivel IN ('municipio','desconocido')) AS mun_eur,
           sum(ingresos_eur) FILTER (nivel = 'canarias') AS can_eur
    FROM fct_vv_mensual JOIN dim_territorio USING (territorio_id)
    WHERE viviendas IS NOT NULL GROUP BY mes)
SELECT count(*) AS meses, max(abs(mun - can)) AS max_dif_viviendas,
       round(max(abs(mun_eur - can_eur)), 0) AS max_dif_eur FROM s;

-- 8. ¿Cuadran los ratios publicados con los míos?
SELECT round(max(abs(tasa_reservada - 100 * viviendas_reservadas / viviendas)), 3) AS max_dif_tasa,
       round(max(abs(noches_por_vivienda_istac - noches_por_vivienda)), 3) AS max_dif_noches_viv,
       count(*) FILTER (viviendas_reservadas > viviendas) AS reservadas_mayor_que_disponibles
FROM fct_vv_mensual WHERE viviendas > 0;

-- 9. Unidad de ingresos: un precio por noche fuera de 40-400 EUR en Canarias
--    delata que han vuelto a cambiar euros por miles.
SELECT round(min(eur_por_noche), 1) AS min_eur_noche, round(max(eur_por_noche), 1) AS max_eur_noche
FROM fct_vv_mensual WHERE territorio_id = 'ES70' AND viviendas IS NOT NULL;

-- 10. El salto de octubre de 2025: septiembre -> octubre, año a año (Canarias)
SELECT year(o.mes) AS anio, s.estancia_media AS estancia_sep, o.estancia_media AS estancia_oct,
       round(100 * (o.estancia_media / s.estancia_media - 1), 1) AS var_estancia_pct,
       round(100 * (o.eur_por_noche / s.eur_por_noche - 1), 1) AS var_eur_noche_pct
FROM fct_vv_mensual o JOIN fct_vv_mensual s
  ON s.territorio_id = o.territorio_id AND s.mes = o.mes - INTERVAL 1 MONTH
WHERE o.territorio_id = 'ES70' AND month(o.mes) = 10 AND o.viviendas IS NOT NULL ORDER BY 1;

-- 11. ¿Es general el salto? Municipios (100+ viviendas) con estancia al alza, sep -> oct
SELECT year(o.mes) AS anio, count(*) AS municipios, count(*) FILTER (o.estancia_media > s.estancia_media) AS suben,
       round(median(100 * (o.estancia_media / s.estancia_media - 1)), 1) AS mediana_pct
FROM fct_vv_mensual o
JOIN fct_vv_mensual s ON s.territorio_id = o.territorio_id AND s.mes = o.mes - INTERVAL 1 MONTH
JOIN dim_territorio d ON d.territorio_id = o.territorio_id AND d.nivel = 'municipio'
WHERE month(o.mes) = 10 AND o.viviendas >= 100 AND s.viviendas >= 100 GROUP BY 1 ORDER BY 1;

-- 12. Revisión: qué decía la v1.29 y qué dice la v1.30 (Canarias)
SELECT a.mes, a.valor AS viviendas_v1_29, b.valor AS viviendas_v1_30,
       round(100 * (b.valor / a.valor - 1), 1) AS revision_pct
FROM stg_observaciones a JOIN stg_observaciones b USING (dataset, territorio_id, mes, medida)
WHERE a.version = '1.29' AND b.version = '1.30' AND territorio_id = 'ES70'
  AND medida = 'VIVIENDAS_VACACIONALES_DISPONIBLES' AND a.valor <> b.valor ORDER BY 1;

-- 13. ¿El repunte de agosto de 2026 es mercado o captura? Julio -> agosto, año a año
SELECT year(o.mes) AS anio,
       round(max(100 * (o.viviendas / s.viviendas - 1)) FILTER (d.nivel = 'canarias'), 1) AS canarias_pct,
       count(*) FILTER (d.nivel = 'municipio') AS municipios,
       count(*) FILTER (d.nivel = 'municipio' AND o.viviendas > s.viviendas) AS suben,
       round(median(100 * (o.viviendas / s.viviendas - 1)) FILTER (d.nivel = 'municipio'), 1) AS mediana_pct
FROM fct_vv_mensual o
JOIN fct_vv_mensual s ON s.territorio_id = o.territorio_id AND s.mes = o.mes - INTERVAL 1 MONTH
JOIN dim_territorio d ON d.territorio_id = o.territorio_id
WHERE month(o.mes) = 8 AND o.viviendas >= 100 AND s.viviendas >= 100 GROUP BY 1 ORDER BY 1;
