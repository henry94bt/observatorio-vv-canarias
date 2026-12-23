-- Todas las inscripciones tienen municipio. Si aparece un nombre nuevo, va a
-- referencia/alias_municipios.csv. Unas pocas dicen una isla que no es la del
-- municipio (3 en diciembre de 2026) y manda el municipio; si pasan del 0,1 %, el
-- cruce por nombre está fallando.
SELECT 'sin municipio' AS motivo, municipio_origen AS detalle, count(*) AS filas
FROM stg_registro WHERE municipio_id IS NULL GROUP BY ALL
UNION ALL
SELECT 'isla distinta', NULL, count(*) FILTER (clave_nombre(r.isla_origen) <> clave_nombre(d.isla)) AS n
FROM stg_registro AS r JOIN dim_territorio AS d ON d.territorio_id = r.municipio_id
HAVING n > 0.001 * count(*);
