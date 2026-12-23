# Decisiones de SQL

Para defender el proyecto en una entrevista. Cada una dice qué se hizo, por qué y qué pasaría si no.

## Modelo

**Capas.** `silver/` lee, tipa y limpia, `gold/` construye las tablas y compara periodos, y `hallazgos/` responde preguntas. Si cambia la API, se toca un archivo.

**`CAST` y no `TRY_CAST`.** Un valor raro rompe la carga. Con `TRY_CAST` se volvería nulo y nadie se enteraría.

**Grano: un territorio y un mes.** El CSV trae una fila por medida. Se pasa a columnas con `max(valor) FILTER (medida = ...)` porque los ratios cruzan medidas de la misma fila.

**La tabla mezcla niveles.** Hay Canarias, islas y municipios. Sin filtrar por `nivel`, una suma cuenta lo mismo tres veces.

**`NULLIF(x, 0)`.** Con cero viviendas el ingreso por vivienda no existe: nulo, no infinito.

## Comparación

**Ventana móvil de dos meses.** La calcula `parametros` a partir del último mes. Un mes solo es ruidoso, y en noviembre de 2026 tres meses habrían cruzado el salto de octubre de 2025.

**Ratio de sumas, no media de ratios.** `sum(ingresos) / sum(viviendas)` da más peso al mes con más viviendas. La media de dos ratios los trataría igual.

**Self-join por fecha y no `LAG()`.** `LAG` coge la fila anterior, aunque falte un año. El join exige el periodo exacto.

**`HAVING count(*) = meses`.** Descarta ventanas incompletas, que darían una caída falsa.

**Mínimo de 100 viviendas.** Por debajo, diez casas mueven un 10 %. Quedan fuera 29 de 88 municipios, con el 3,9 % de las viviendas en noviembre de 2026.

## Precio o noches

Ingreso por vivienda = noches × precio. Si suben los dos, hay un trozo que es de ambos y no se sabe a quién dárselo. Con logaritmos el producto pasa a suma y ese trozo desaparece: `aporte_precio + aporte_noches = variación total`. Se llama descomposición LMDI.

Se da en puntos y no en «% del total» porque, si la variación ronda cero, ese porcentaje se dispara.

## Pruebas

**Una prueba es una consulta que no debe devolver filas.** Es la misma idea que usa dbt. Si alguna devuelve algo, no se exporta nada.

**Unidad de los ingresos.** Se compara el precio por noche calculado con el ADR que el ISTAC publica en otro dataset. Un cambio de euros a miles lo desvía por mil. Un rango fijo en euros se quedaría viejo con la inflación.

**Saltos en la serie.** Se compara cada mes con lo normal para ese mes del año, no con el mes anterior a secas: agosto siempre sube. Los umbrales se ajustaron mirando esta misma serie, así que son un aviso para revisar, no una prueba estadística.

## Lo que no se puede afirmar

- Que haya más o menos viviendas *anunciadas*: solo se ven las que tienen reservas.
- Que los propietarios ganen más en términos reales: falta descontar la inflación.
- Que el crecimiento de agosto de 2026 sea real: puede ser un cambio en la captura.
- Por qué pasa nada de esto: los datos describen, no explican.
