-- @titulo   Viviendas vacacionales inscritas en el registro, por municipio
-- @pregunta ¿Dónde están las viviendas inscritas y cuánto pesan sobre la población?
-- @periodo  registro
-- @fuentes  registro poblacion vivienda
-- @columna  municipio_id            Código INE del municipio
-- @columna  municipio               Nombre del municipio
-- @columna  isla                    Isla
-- @columna  inscritas               Viviendas vacacionales inscritas en el registro (dato oficial, sin duplicados)
-- @columna  plazas_inscritas        Plazas que declaran
-- @columna  cuota_pct               Parte del total de Canarias, en % (calculado)
-- @columna  habitantes              Población oficial del último año disponible
-- @columna  inscritas_por_1000_hab  Viviendas inscritas por cada 1.000 habitantes (calculado)
-- @columna  con_reservas            Viviendas «disponibles» del ISTAC en su último mes: con alguna reserva en ese mes o en el anterior
SELECT
    r.territorio_id                                              AS municipio_id,
    r.nombre                                                     AS municipio,
    r.isla,
    r.viviendas::INTEGER                                         AS inscritas,
    r.plazas::INTEGER                                            AS plazas_inscritas,
    round(100 * r.viviendas / sum(r.viviendas) OVER (), 2)       AS cuota_pct,
    r.habitantes,
    round(r.viviendas_por_1000_hab, 1)                           AS inscritas_por_1000_hab,
    f.viviendas::INTEGER                                         AS con_reservas
FROM v_registro_actual AS r
CROSS JOIN parametros AS p
LEFT JOIN fct_vv_mensual AS f ON f.territorio_id = r.territorio_id AND f.mes = p.hasta
WHERE r.nivel = 'municipio'
ORDER BY r.viviendas DESC, r.territorio_id;
