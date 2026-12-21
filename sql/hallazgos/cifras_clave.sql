-- @titulo   Cifras clave para titulares y textos
-- @pregunta ¿Qué números se citan en la web y en redes?
-- @periodo  ventana
-- @columna  cifra   Identificador estable de la cifra
-- @columna  valor   Valor numérico
-- @columna  unidad  Unidad del valor
WITH can AS (SELECT * FROM v_comparativa WHERE nivel = 'canarias'),
     mun AS (SELECT * FROM v_comparativa WHERE nivel = 'municipio')
SELECT cifra, valor, unidad FROM (
    SELECT 1 AS n, 'viviendas' AS cifra, round(viviendas)::DOUBLE AS valor, 'viviendas, media mensual' AS unidad FROM can
    UNION ALL SELECT 2, 'var_viviendas', round(var_viviendas, 1), '%' FROM can
    UNION ALL SELECT 3, 'ingresos', round(ingresos), 'euros en el periodo' FROM can
    UNION ALL SELECT 4, 'var_ingresos', round(var_ingresos, 1), '%' FROM can
    UNION ALL SELECT 5, 'ingreso_por_vivienda_mes', round(ingreso_viv_mes), 'euros por vivienda y mes' FROM can
    UNION ALL SELECT 6, 'var_ingreso_por_vivienda', round(var_ingreso_viv, 1), '%' FROM can
    UNION ALL SELECT 7, 'municipios_analizados', count(*), 'municipios' FROM mun
    UNION ALL SELECT 8, 'municipios_que_crecen', count(*) FILTER (var_viviendas > 0), 'municipios' FROM mun
    UNION ALL SELECT 9, 'municipios_que_vuelven_a_crecer', count(*) FILTER (var_viviendas > 0 AND var_viviendas_anterior < 0), 'municipios' FROM mun
    UNION ALL SELECT 10, 'municipios_que_ganan_mas_por_vivienda', count(*) FILTER (var_ingreso_viv > 0), 'municipios' FROM mun
) ORDER BY n;
