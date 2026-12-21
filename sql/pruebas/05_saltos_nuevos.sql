-- Un salto que no está en referencia/saltos_conocidos.csv para la publicación.
-- Salto = el 90 % de los municipios se mueve en el mismo sentido Y la mediana se
-- aparta de lo normal para ese mes del año (mediana de los años anteriores).
-- Umbrales calibrados con la serie sep 2021 - nov 2026: son un aviso para mirar,
-- no una prueba estadística.
WITH largo AS (
    SELECT territorio_id, mes, viviendas AS n, medida, valor
    FROM (SELECT territorio_id, mes, viviendas, viviendas AS v, estancia_media, eur_por_noche FROM fct_vv_mensual)
    UNPIVOT (valor FOR medida IN (v AS 'viviendas', estancia_media, eur_por_noche))
), mensual AS (
    SELECT o.medida, o.mes,
           avg((o.valor > s.valor)::INT)            AS suben,
           median(100 * (o.valor / s.valor - 1))    AS mediana
    FROM largo o
    JOIN largo s ON s.territorio_id = o.territorio_id AND s.medida = o.medida
                AND s.mes = o.mes - INTERVAL 1 MONTH
    JOIN dim_territorio d ON d.territorio_id = o.territorio_id AND d.nivel = 'municipio'
    WHERE o.n >= 100 AND s.n >= 100
      AND o.mes >= DATE '2021-09-01'                -- fuera la pandemia
    GROUP BY o.medida, o.mes
), comparado AS (
    SELECT a.medida, a.mes, a.suben, a.mediana, median(b.mediana) AS normal
    FROM mensual a
    JOIN mensual b ON b.medida = a.medida AND month(b.mes) = month(a.mes) AND b.mes < a.mes
    GROUP BY ALL HAVING count(*) >= 3
)
SELECT c.medida, c.mes, round(c.suben, 2) AS proporcion_que_sube,
       round(c.mediana, 1) AS mediana_pct, round(c.normal, 1) AS normal_pct
FROM comparado c
LEFT JOIN ref_saltos r ON r.medida = c.medida AND r.mes = c.mes
WHERE r.mes IS NULL
  AND (c.suben >= 0.9 OR c.suben <= 0.1)
  AND abs(c.mediana - c.normal) >= CASE c.medida WHEN 'viviendas' THEN 7 ELSE 15 END;
