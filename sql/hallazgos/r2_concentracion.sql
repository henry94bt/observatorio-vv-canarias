-- @titulo   Concentración territorial de las viviendas inscritas
-- @pregunta ¿Está repartida la vivienda vacacional o se concentra en pocos municipios?
-- @periodo  registro
-- @fuentes  registro poblacion
-- @columna  nivel                   canarias o isla
-- @columna  territorio              Nombre del territorio
-- @columna  municipios              Municipios que tiene
-- @columna  inscritas               Viviendas inscritas
-- @columna  inscritas_por_1000_hab  Viviendas inscritas por cada 1.000 habitantes
-- @columna  municipio_principal     Municipio con más viviendas inscritas
-- @columna  cuota_principal_pct     Parte de ese municipio, en %
-- @columna  cuota_tres_pct          Parte de los tres primeros, en %
-- @columna  hhi                     Índice de Herfindahl-Hirschman, de 0 (repartido) a 10.000 (todo en uno)
-- @columna  hhi_reparto_igual       El mismo índice si todos los municipios tuvieran las mismas
--
-- El HHI solo no compara islas: con 3 municipios nunca baja de 3.333. Por eso va
-- al lado el valor que tendría un reparto igual.
WITH m AS (
    SELECT 'canarias' AS nivel, 'ES70' AS id, nombre, territorio_id, viviendas FROM v_registro_actual WHERE nivel = 'municipio'
    UNION ALL
    SELECT 'isla', i.territorio_id, r.nombre, r.territorio_id, r.viviendas
    FROM v_registro_actual AS r JOIN dim_territorio AS i ON i.nivel = 'isla' AND i.nombre = r.isla
    WHERE r.nivel = 'municipio'
), c AS (
    SELECT *, 100 * viviendas / sum(viviendas) OVER (PARTITION BY id) AS cuota,
           row_number() OVER (PARTITION BY id ORDER BY viviendas DESC, territorio_id) AS puesto
    FROM m
)
SELECT c.nivel, any_value(t.nombre) AS territorio, count(*)::INTEGER AS municipios,
       any_value(t.viviendas)::INTEGER AS inscritas,
       round(any_value(t.viviendas_por_1000_hab), 1) AS inscritas_por_1000_hab,
       max(c.nombre) FILTER (puesto = 1) AS municipio_principal,
       round(max(cuota) FILTER (puesto = 1), 1) AS cuota_principal_pct,
       round(sum(cuota) FILTER (puesto <= 3), 1) AS cuota_tres_pct,
       round(sum(cuota * cuota))::INTEGER AS hhi,
       round(10000 / count(*))::INTEGER AS hhi_reparto_igual
FROM c JOIN v_registro_actual AS t ON t.territorio_id = c.id
GROUP BY c.nivel, c.id
ORDER BY c.nivel, inscritas DESC;
