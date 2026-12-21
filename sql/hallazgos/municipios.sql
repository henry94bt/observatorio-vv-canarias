-- @titulo   Los 88 municipios y si se pueden comparar
-- @pregunta ¿Qué municipios entran en el análisis?
-- @periodo  ventana
-- @columna  municipio_id  Código INE del municipio
-- @columna  municipio     Nombre del municipio
-- @columna  isla          Isla
-- @columna  comparable    true si tiene 100 viviendas o más de media en los tres años comparados
SELECT d.territorio_id AS municipio_id, d.nombre AS municipio, d.isla,
       c.territorio_id IS NOT NULL AS comparable
FROM dim_territorio AS d
LEFT JOIN v_comparativa AS c USING (territorio_id)
WHERE d.nivel = 'municipio'
ORDER BY d.isla, d.nombre;
