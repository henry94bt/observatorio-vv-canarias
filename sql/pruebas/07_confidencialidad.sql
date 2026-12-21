-- Hoy no hay ninguna celda marcada. Si aparece una, hay que decidir qué hacer.
SELECT territorio_id, mes, medida, confidencialidad, estado
FROM stg_observaciones
WHERE vigente AND (confidencialidad IS NOT NULL OR estado IS NOT NULL) LIMIT 20;
