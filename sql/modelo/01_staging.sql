-- STAGING: leer, renombrar y tipar. Sin reglas de negocio.

CREATE OR REPLACE TABLE stg_manifiesto AS
SELECT dataset, version, vigente, publicado::TIMESTAMPTZ AS publicado, archivo
FROM read_json('data/raw/manifiesto.json');

-- all_varchar: tipo yo, no el autodetector. CAST (no TRY_CAST) para que un
-- valor raro rompa la carga en vez de convertirse en NULL sin que nadie lo vea.
CREATE OR REPLACE TABLE stg_observaciones AS
SELECT
    m.dataset,
    m.version,
    m.vigente,
    r.TERRITORIO_CODE                                        AS territorio_id,
    strptime(r.TIME_PERIOD_CODE, '%Y-M%m')::DATE             AS mes,
    r.INTERVALOS_PLAZAS_CODE                                 AS intervalo_plazas,
    r.MEDIDAS_CODE                                           AS medida,
    r.OBS_VALUE::DOUBLE                                      AS valor,
    r."CONFIDENCIALIDAD_OBSERVACION#es"                      AS confidencialidad,
    r."ESTADO_OBSERVACION#es"                                AS estado
FROM read_csv('data/raw/C00065A_*.csv', header = true, all_varchar = true,
              union_by_name = true, filename = true) AS r
JOIN stg_manifiesto AS m
  ON m.archivo = parse_filename(r.filename);

CREATE OR REPLACE TABLE stg_territorios AS
SELECT * FROM read_csv('data/raw/territorios.csv', header = true, all_varchar = true);
