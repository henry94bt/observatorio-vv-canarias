-- La comparación con el año anterior no puede cruzar un salto en noches o precio:
-- los dos periodos deben quedar del mismo lado. (El de viviendas sí se tolera,
-- pero sale como aviso en cada exportación.)
SELECT s.mes, s.medida, p.desde - INTERVAL 1 YEAR AS inicio_comparacion, p.hasta
FROM ref_saltos s CROSS JOIN parametros p
WHERE s.medida IN ('estancia_media', 'eur_por_noche')
  AND s.mes > p.desde - INTERVAL 1 YEAR AND s.mes <= p.hasta;
