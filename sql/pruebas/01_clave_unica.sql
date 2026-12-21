-- La clave (dataset, versión, territorio, mes, intervalo, medida) no se repite.
SELECT dataset, version, territorio_id, mes, intervalo_plazas, medida, count(*) AS veces
FROM stg_observaciones GROUP BY ALL HAVING count(*) > 1 LIMIT 20;
