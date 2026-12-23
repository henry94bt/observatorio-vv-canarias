-- GOLD, comparativa: los dos últimos meses frente a los mismos de años anteriores.

CREATE OR REPLACE TABLE ref_saltos AS
SELECT mes::DATE AS mes, medida, aviso
FROM read_csv(getvariable('raiz') || '/referencia/saltos_conocidos.csv', header = true, all_varchar = true);

-- La ventana se mueve sola con cada publicación: nada de fechas a mano.
-- Dos meses: uno solo es ruidoso, y tres cruzarían el salto de octubre de 2025.
CREATE OR REPLACE TABLE parametros AS
SELECT max(mes) - INTERVAL 1 MONTH AS desde,
       max(mes)                    AS hasta,
       2                           AS meses,
       100                         AS min_viviendas
FROM fct_vv_mensual WHERE viviendas IS NOT NULL;

-- GRANO: un territorio y una ventana (0 = actual, 1 = hace un año, 2 = hace dos).
-- Ratio de sumas, no media de ratios: un mes con más viviendas debe pesar más.
CREATE OR REPLACE VIEW v_ventanas AS
SELECT
    f.territorio_id,
    n.hace_anios,
    avg(f.viviendas)                                   AS viviendas,
    sum(f.ingresos_eur)                                AS ingresos_eur,
    sum(f.ingresos_eur) / nullif(sum(f.viviendas), 0)  AS ingreso_viv_mes,
    sum(f.noches)       / nullif(sum(f.viviendas), 0)  AS noches_viv_mes,
    sum(f.ingresos_eur) / nullif(sum(f.noches), 0)     AS eur_por_noche
FROM fct_vv_mensual AS f
CROSS JOIN parametros AS p
CROSS JOIN (VALUES (0), (1), (2)) AS n(hace_anios)
WHERE f.viviendas IS NOT NULL
  AND f.mes BETWEEN p.desde - to_years(n.hace_anios) AND p.hasta - to_years(n.hace_anios)
GROUP BY f.territorio_id, n.hace_anios, p.meses
HAVING count(*) = p.meses;             -- nunca una ventana a medias

-- Self-join por año y no LAG(): LAG coge «la fila anterior», y si falta un año
-- compararía con otro sin avisar. El join no encuentra pareja y no sale.
CREATE OR REPLACE VIEW v_comparativa AS
SELECT
    d.territorio_id, d.nombre, d.isla, d.nivel,
    c.viviendas       AS viviendas_hace_2,
    b.viviendas       AS viviendas_hace_1,
    a.viviendas       AS viviendas,
    b.ingresos_eur    AS ingresos_hace_1,
    a.ingresos_eur    AS ingresos,
    b.ingreso_viv_mes AS ingreso_viv_mes_hace_1,
    a.ingreso_viv_mes AS ingreso_viv_mes,
    100 * (b.viviendas       / c.viviendas       - 1) AS var_viviendas_anterior,
    100 * (a.viviendas       / b.viviendas       - 1) AS var_viviendas,
    100 * (a.ingresos_eur    / b.ingresos_eur    - 1) AS var_ingresos,
    100 * (a.ingreso_viv_mes / b.ingreso_viv_mes - 1) AS var_ingreso_viv,
    100 * (a.noches_viv_mes  / b.noches_viv_mes  - 1) AS var_noches_viv,
    100 * (a.eur_por_noche   / b.eur_por_noche   - 1) AS var_eur_noche
FROM dim_territorio AS d
CROSS JOIN parametros AS p
JOIN v_ventanas AS a ON a.territorio_id = d.territorio_id AND a.hace_anios = 0
JOIN v_ventanas AS b ON b.territorio_id = d.territorio_id AND b.hace_anios = 1
JOIN v_ventanas AS c ON c.territorio_id = d.territorio_id AND c.hace_anios = 2
-- Con menos de 100 viviendas, diez casas mueven un 10 %: fuera del ranking.
WHERE d.nivel IN ('canarias', 'isla')
   OR (d.nivel = 'municipio'
       AND least(a.viviendas, b.viviendas, c.viviendas) >= p.min_viviendas);
