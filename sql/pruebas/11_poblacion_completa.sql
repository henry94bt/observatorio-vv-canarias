-- El último año trae los 88 municipios y suman Canarias.
SELECT h.anio, count(*) FILTER (d.nivel = 'municipio') AS municipios,
       sum(habitantes) FILTER (d.nivel = 'municipio') AS suma, max(habitantes) FILTER (d.nivel = 'canarias') AS canarias
FROM poblacion AS h JOIN dim_territorio AS d USING (territorio_id), parametros_registro AS p
WHERE h.anio = p.anio_poblacion GROUP BY h.anio
HAVING municipios <> 88 OR suma <> canarias;
