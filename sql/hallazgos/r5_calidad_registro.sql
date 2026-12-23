-- @titulo   Calidad del registro en la última foto
-- @pregunta ¿Qué problemas trae el registro y qué se hizo con ellos?
-- @periodo  registro
-- @fuentes  registro
-- @columna  comprobacion  Qué se comprueba
-- @columna  filas         Filas afectadas
-- @columna  pct           Sobre el total de filas del archivo, en %
-- @columna  tratamiento   Qué se hace con ellas
WITH t AS (SELECT count(*) AS n FROM stg_registro), c AS (
    SELECT 1 AS o, 'Filas del archivo original' AS comprobacion, count(*) AS filas, 'Punto de partida' AS tratamiento FROM stg_registro
    UNION ALL SELECT 2, 'Identificador repetido', count(*), 'Se cuenta una vez' FROM stg_registro WHERE repeticion > 1 AND id_valido
    UNION ALL SELECT 3, 'Identificador mal formado', count(*), 'Se conserva: no se puede deduplicar' FROM stg_registro WHERE NOT id_valido
    UNION ALL SELECT 4, 'Sin coordenadas (0,0)', count(*), 'No afecta: se trabaja por municipio' FROM stg_registro WHERE coordenadas = 'sin coordenadas'
    UNION ALL SELECT 5, 'Coordenadas fuera de Canarias', count(*), 'No afecta: se trabaja por municipio' FROM stg_registro WHERE coordenadas = 'fuera de Canarias'
    UNION ALL SELECT 6, 'Cero plazas', count(*), 'Cuenta como vivienda y suma cero plazas' FROM stg_registro WHERE plazas = 0
    UNION ALL SELECT 7, 'Más de 20 plazas', count(*), 'Se conserva sin corregir' FROM stg_registro WHERE plazas > 20
    UNION ALL SELECT 8, 'Isla que no es la del municipio', count(*), 'Manda el municipio' FROM stg_registro AS r JOIN dim_territorio AS d ON d.territorio_id = r.municipio_id WHERE clave_nombre(r.isla_origen) <> clave_nombre(d.isla)
    UNION ALL SELECT 9, 'Viviendas tras la limpieza', count(*), 'Base del análisis' FROM registro_vivienda
)
SELECT comprobacion, filas::INTEGER AS filas, round(100 * filas / t.n, 2) AS pct, tratamiento FROM c CROSS JOIN t ORDER BY o;
