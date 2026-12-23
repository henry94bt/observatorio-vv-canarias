-- Una descarga cortada o duplicada: más de un 2 % de identificadores repetidos, o
-- un total que cambia más de un 15 % entre dos fotos seguidas.
SELECT 'repetidos' AS motivo, 100 * count(*) FILTER (repeticion > 1 AND id_valido) / count(*) AS pct
FROM stg_registro HAVING pct > 2
UNION ALL
SELECT 'salto en ' || fecha, pct FROM (
    SELECT fecha, 100 * (viviendas / lag(viviendas) OVER (ORDER BY fecha) - 1) AS pct FROM registro_procedencia
) WHERE abs(pct) > 15;
