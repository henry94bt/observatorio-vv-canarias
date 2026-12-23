-- SILVER, Registro General Turístico: una fila por vivienda inscrita.
-- El nombre comercial y la dirección se quedan en bronze: identifican casas
-- concretas y ningún análisis los necesita.

CREATE OR REPLACE MACRO clave_nombre(t) AS lower(strip_accents(trim(t)));

-- El registro da el nombre del municipio y no su código.
CREATE OR REPLACE TABLE municipio_por_nombre AS
SELECT clave_nombre(nombre) AS clave, territorio_id AS municipio_id
FROM stg_territorios WHERE granularidad = 'MUNICIPALITIES'
UNION ALL
SELECT clave_nombre(nombre_registro), municipio_id
FROM read_csv(getvariable('raiz') || '/referencia/alias_municipios.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_registro AS
SELECT
    (m.publicado AT TIME ZONE 'UTC')::DATE                               AS fecha,
    trim(r.establecimiento_id)                                           AS establecimiento_id,
    regexp_full_match(trim(r.establecimiento_id), '(VV|A)-\d{2}-\d-\d{7}') AS id_valido,
    trim(r.direccion_municipio_nombre)                                   AS municipio_origen,
    trim(r.direccion_isla_nombre)                                        AS isla_origen,
    n.municipio_id,
    r.plazas::INTEGER                                                    AS plazas,
    -- 0,0 es «sin coordenadas», no un punto del golfo de Guinea.
    CASE
        WHEN r.latitud::DOUBLE = 0 AND r.longitud::DOUBLE = 0 THEN 'sin coordenadas'
        WHEN r.latitud::DOUBLE BETWEEN 27.5 AND 29.5
         AND r.longitud::DOUBLE BETWEEN -18.3 AND -13.3 THEN 'correctas'
        ELSE 'fuera de Canarias'
    END                                                                  AS coordenadas,
    -- Orden estable para elegir siempre la misma fila de un identificador repetido.
    row_number() OVER (PARTITION BY trim(r.establecimiento_id)
                       ORDER BY r.direccion_localidad_nombre = '_U', r.direccion_municipio_nombre,
                                r.direccion, r.plazas::INTEGER)          AS repeticion
FROM read_csv(getvariable('raiz') || '/data/bronze/registro/*.csv', delim = ';', quote = '"', header = true,
              all_varchar = true, filename = true) AS r
JOIN stg_manifiesto AS m
  ON m.archivo = parse_filename(r.filename) AND m.vigente
LEFT JOIN municipio_por_nombre AS n
  ON n.clave = clave_nombre(r.direccion_municipio_nombre);

-- GRANO: una inscripción. Los identificadores mal formados están cortados y
-- coinciden entre casas distintas: con ellos no se puede deduplicar.
CREATE OR REPLACE TABLE registro_vivienda AS
SELECT fecha, establecimiento_id, id_valido, municipio_id, isla_origen, plazas, coordenadas
FROM stg_registro
WHERE repeticion = 1 OR NOT id_valido;
