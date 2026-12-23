-- @titulo   Plazas de vivienda vacacional y plazas de hoteles y apartamentos, por isla
-- @pregunta ¿Cuánto pesa la vivienda vacacional al lado del alojamiento turístico tradicional?
-- @periodo  registro
-- @fuentes  registro plazas
-- @columna  territorio             Isla o Canarias
-- @columna  plazas_vv              Plazas declaradas por las viviendas inscritas
-- @columna  plazas_hotel           Plazas en hoteles abiertos, media de los últimos 12 meses
-- @columna  plazas_apartamento     Plazas en apartamentos abiertos, media de los últimos 12 meses
-- @columna  vv_por_100_regladas    Plazas de vivienda vacacional por cada 100 de hotel y apartamento (calculado)
SELECT r.nombre AS territorio, r.plazas::INTEGER AS plazas_vv,
       round(h.plazas)::INTEGER AS plazas_hotel, round(a.plazas)::INTEGER AS plazas_apartamento,
       round(100 * r.plazas / (h.plazas + a.plazas), 1) AS vv_por_100_regladas
FROM v_registro_actual AS r
LEFT JOIN agg_plazas_12m AS h ON h.territorio_id = r.territorio_id AND h.tipo = 'hotel'
LEFT JOIN agg_plazas_12m AS a ON a.territorio_id = r.territorio_id AND a.tipo = 'apartamento'
WHERE r.nivel IN ('canarias', 'isla')
ORDER BY r.nivel, r.plazas DESC;
