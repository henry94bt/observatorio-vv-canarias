-- GOLD, registro: una foto al mes por municipio.
-- La fuente no publica fechas de alta ni versiones anteriores: la evolución solo
-- se puede ver guardando una foto cada mes. La primera foto de un mes manda; las
-- descargas posteriores del mismo mes no la cambian.

CREATE OR REPLACE TABLE registro_procedencia AS
WITH guardadas AS (
    SELECT * FROM read_csv(getvariable('raiz') || '/historico/registro_procedencia.csv', header = true, columns = {
        'fecha': 'DATE', 'publicado': 'TIMESTAMPTZ', 'descargado_en': 'TIMESTAMPTZ', 'sha256': 'VARCHAR',
        'filas_origen': 'INTEGER', 'viviendas': 'INTEGER', 'url': 'VARCHAR'})
), nueva AS (
    SELECT (SELECT any_value(fecha) FROM registro_vivienda) AS fecha, m.publicado, m.descargado_en, m.sha256,
           (SELECT count(*) FROM stg_registro)::INTEGER AS filas_origen,
           (SELECT count(*) FROM registro_vivienda)::INTEGER AS viviendas, m.url
    FROM stg_manifiesto AS m WHERE m.fuente = 'registro' AND m.vigente
)
SELECT * FROM guardadas
UNION ALL
SELECT * FROM nueva
WHERE date_trunc('month', fecha) NOT IN (SELECT date_trunc('month', fecha) FROM guardadas);

-- GRANO: un municipio y una foto.
CREATE OR REPLACE TABLE fct_registro_municipio AS
WITH guardadas AS (
    SELECT * FROM read_csv(getvariable('raiz') || '/historico/registro_municipio.csv', header = true, columns = {
        'fecha': 'DATE', 'municipio_id': 'VARCHAR', 'viviendas': 'INTEGER', 'plazas': 'INTEGER'})
)
SELECT * FROM guardadas
UNION ALL
SELECT fecha, municipio_id, count(*)::INTEGER, sum(plazas)::INTEGER
FROM registro_vivienda
WHERE date_trunc('month', fecha) NOT IN (SELECT date_trunc('month', fecha) FROM guardadas)
GROUP BY fecha, municipio_id;

CREATE OR REPLACE TABLE parametros_registro AS
SELECT (SELECT max(fecha) FROM fct_registro_municipio) AS fecha,
       (SELECT max(anio) FROM poblacion)               AS anio_poblacion;

-- GRANO: un territorio (municipio, isla o Canarias) en la última foto.
CREATE OR REPLACE VIEW v_registro_actual AS
WITH ultima AS (
    SELECT d.isla, r.municipio_id, r.viviendas, r.plazas
    FROM fct_registro_municipio AS r
    JOIN parametros_registro AS p ON p.fecha = r.fecha
    JOIN dim_territorio AS d ON d.territorio_id = r.municipio_id
), niveles AS (
    SELECT municipio_id AS territorio_id, viviendas, plazas FROM ultima
    UNION ALL
    SELECT i.territorio_id, sum(u.viviendas), sum(u.plazas)
    FROM ultima AS u JOIN dim_territorio AS i ON i.nivel = 'isla' AND i.nombre = u.isla
    GROUP BY i.territorio_id
    UNION ALL
    SELECT 'ES70', sum(viviendas), sum(plazas) FROM ultima
)
SELECT n.territorio_id, d.nombre, d.nivel, d.isla, n.viviendas, n.plazas, h.habitantes,
       1000 * n.viviendas / nullif(h.habitantes, 0) AS viviendas_por_1000_hab
FROM niveles AS n
JOIN dim_territorio AS d USING (territorio_id)
CROSS JOIN parametros_registro AS p
LEFT JOIN silver.poblacion AS h ON h.territorio_id = n.territorio_id AND h.anio = p.anio_poblacion;
