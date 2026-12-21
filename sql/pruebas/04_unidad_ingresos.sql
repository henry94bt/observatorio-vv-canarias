-- ¿Siguen los ingresos en miles de euros? Hasta la v1.34 venían en euros.
-- Mi precio por noche debe parecerse al ADR que publica el ISTAC aparte; un
-- cambio de unidad lo desviaría por mil. No depende de la inflación.
SELECT mes, eur_por_noche, adr_istac
FROM fct_vv_mensual
WHERE territorio_id = 'ES70' AND viviendas IS NOT NULL
  AND (eur_por_noche / adr_istac NOT BETWEEN 0.5 AND 2);
