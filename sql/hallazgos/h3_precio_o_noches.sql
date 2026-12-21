-- @titulo   De dónde sale el cambio en el ingreso por vivienda: precio o noches
-- @pregunta ¿Se gana más porque sube el precio o porque se reservan más noches?
-- @periodo  ventana
-- @columna  nivel                            canarias, isla o municipio
-- @columna  territorio_id                    Código del territorio
-- @columna  territorio                       Nombre del territorio
-- @columna  isla                             Isla; vacío para Canarias
-- @columna  ingreso_vivienda_mes_hace_1_anio Ingreso por vivienda disponible y mes un año antes, en euros
-- @columna  ingreso_vivienda_mes_eur         Ingreso por vivienda disponible y mes, en euros
-- @columna  var_ingreso_vivienda_pct         Variación del ingreso por vivienda, en %
-- @columna  aporte_precio_pp                 Puntos de esa variación que pone el precio por noche
-- @columna  aporte_noches_pp                 Puntos de esa variación que ponen las noches reservadas
-- @columna  var_precio_noche_pct             Variación del precio por noche, en %
-- @columna  var_noches_vivienda_pct          Variación de las noches reservadas por vivienda, en %
--
-- ingreso por vivienda = noches x precio. Con logaritmos el producto se vuelve
-- suma, y cada factor recibe su parte sin que sobre un término cruzado:
--   aporte_precio + aporte_noches = variación total.
-- En puntos y no en % del total: si la variación ronda cero, un «% del total»
-- se dispara y no dice nada.
WITH escala AS (
    SELECT *,
           -- puntos porcentuales por unidad de logaritmo; el límite en cero es 100
           CASE WHEN abs(var_ingreso_viv) < 1e-9 THEN 100
                ELSE var_ingreso_viv / ln(1 + var_ingreso_viv / 100) END AS k
    FROM v_comparativa
)
SELECT
    nivel,
    territorio_id,
    nombre                                        AS territorio,
    isla,
    round(ingreso_viv_mes_hace_1)::INTEGER        AS ingreso_vivienda_mes_hace_1_anio,
    round(ingreso_viv_mes)::INTEGER               AS ingreso_vivienda_mes_eur,
    round(var_ingreso_viv, 1)                     AS var_ingreso_vivienda_pct,
    round(k * ln(1 + var_eur_noche / 100), 2)     AS aporte_precio_pp,
    round(k * ln(1 + var_noches_viv / 100), 2)    AS aporte_noches_pp,
    round(var_eur_noche, 1)                       AS var_precio_noche_pct,
    round(var_noches_viv, 1)                      AS var_noches_vivienda_pct
FROM escala
ORDER BY nivel, var_ingreso_viv DESC, territorio_id;
