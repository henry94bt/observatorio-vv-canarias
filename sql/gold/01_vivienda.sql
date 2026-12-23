-- GOLD: la dimensión de territorios y los hechos de vivienda vacacional.

CREATE OR REPLACE TABLE dim_territorio AS
SELECT
    t.territorio_id,
    t.nombre,
    CASE t.granularidad
        WHEN 'REGIONS'        THEN 'canarias'
        WHEN 'ISLANDS'        THEN 'isla'
        WHEN 'MUNICIPALITIES' THEN 'municipio'
        ELSE 'desconocido'
    END                                                      AS nivel,
    CASE t.granularidad
        WHEN 'ISLANDS'        THEN t.nombre
        WHEN 'MUNICIPALITIES' THEN p.nombre
    END                                                      AS isla
FROM stg_territorios AS t
LEFT JOIN stg_territorios AS p ON p.territorio_id = t.padre_id;

-- GRANO: un territorio y un mes. El CSV viene en largo (una fila por medida);
-- se pasa a ancho porque los ratios cruzan medidas de la misma fila.
-- OJO: contiene Canarias, islas y municipios. Filtrar siempre por nivel antes
-- de sumar o se cuenta todo tres veces.
CREATE OR REPLACE TABLE fct_vv_mensual AS
WITH ancho AS (
    SELECT
        territorio_id,
        mes,
        max(valor) FILTER (medida = 'VIVIENDAS_VACACIONALES_DISPONIBLES')        AS viviendas,
        max(valor) FILTER (medida = 'VIVIENDAS_VACACIONALES_RESERVADAS')         AS viviendas_reservadas,
        max(valor) FILTER (medida = 'PLAZAS_DISPONIBLES')                        AS plazas,
        max(valor) FILTER (medida = 'DIAS_RESERVADOS')                           AS noches,
        max(valor) FILTER (medida = 'INGRESOS_TOTALES') * 1000                   AS ingresos_eur,
        max(valor) FILTER (medida = 'ESTANCIA_MEDIA_VIVIENDA_VACACIONAL')        AS estancia_media,
        max(valor) FILTER (medida = 'TASA_VIVIENDA_RESERVADA')                   AS tasa_reservada,
        max(valor) FILTER (medida = 'MEDIA_DIAS_RESERVADOS_VIVIENDA_VACACIONAL') AS noches_por_vivienda_istac,
        max(valor) FILTER (medida = 'ADR')                                       AS adr_istac
    FROM stg_observaciones
    WHERE vigente AND intervalo_plazas = '_T'
    GROUP BY territorio_id, mes
)
SELECT
    *,
    -- NULLIF: con cero viviendas el ratio no existe; NULL, no error ni infinito.
    ingresos_eur / nullif(viviendas, 0) AS ingreso_por_vivienda,
    noches       / nullif(viviendas, 0) AS noches_por_vivienda,
    ingresos_eur / nullif(noches, 0)    AS eur_por_noche
FROM ancho
WHERE viviendas IS NOT NULL OR noches IS NOT NULL;
