-- SILVER: población y plazas de hoteles y apartamentos, del ISTAC.

-- Estos conjuntos llaman 38013_2007 a la Frontera de hoy (desde que se separó
-- El Pinar) y 38013_1912 a la de antes. El de vivienda usa 38013 a secas.
CREATE OR REPLACE MACRO codigo_actual(c) AS CASE c WHEN '38013_2007' THEN '38013' ELSE c END;

CREATE OR REPLACE TABLE poblacion AS
SELECT codigo_actual(r.TERRITORIO_CODE) AS territorio_id,
       r.TIME_PERIOD_CODE::INTEGER      AS anio,
       r.OBS_VALUE::INTEGER             AS habitantes
FROM read_csv(getvariable('raiz') || '/data/bronze/istac/C00025A_000002__v*.csv', header = true, all_varchar = true,
              filename = true) AS r
JOIN stg_manifiesto AS m ON m.archivo = parse_filename(r.filename) AND m.vigente
WHERE r.MEDIDAS_CODE = 'POBLACION' AND r.OBS_VALUE IS NOT NULL;

-- Se conservan los nulos: «confidencial» no es cero.
CREATE OR REPLACE TABLE plazas_turisticas AS
SELECT codigo_actual(r.TERRITORIO_CODE)              AS territorio_id,
       strptime(r.TIME_PERIOD_CODE, '%Y-M%m')::DATE  AS mes,
       CASE m.dataset WHEN 'C00065A_000001' THEN 'hotel' ELSE 'apartamento' END AS tipo,
       r.OBS_VALUE::DOUBLE                           AS plazas,
       r."CONFIDENCIALIDAD_OBSERVACION#es" IS NOT NULL AS confidencial
FROM read_csv([getvariable('raiz') || '/data/bronze/istac/C00065A_000001__v*.csv', getvariable('raiz') || '/data/bronze/istac/C00065A_000002__v*.csv'],
              header = true, all_varchar = true, union_by_name = true, filename = true) AS r
JOIN stg_manifiesto AS m ON m.archivo = parse_filename(r.filename) AND m.vigente
WHERE r.MEDIDAS_CODE = 'PLAZAS' AND r.ALOJAMIENTO_TURISTICO_CATEGORIA_CODE = '_T'
  AND regexp_full_match(r.TIME_PERIOD_CODE, '\d{4}-M\d{2}');
