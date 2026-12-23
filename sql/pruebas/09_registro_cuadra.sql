-- Cada foto tiene los 88 municipios y suma las viviendas que anotó su procedencia.
SELECT p.fecha, p.viviendas AS anotadas, sum(f.viviendas) AS sumadas, count(f.municipio_id) AS municipios
FROM registro_procedencia AS p LEFT JOIN fct_registro_municipio AS f USING (fecha)
GROUP BY p.fecha, p.viviendas
HAVING sumadas IS DISTINCT FROM anotadas OR municipios <> 88;
