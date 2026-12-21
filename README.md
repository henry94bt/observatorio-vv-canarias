# Observatorio de la vivienda vacacional en Canarias

¿Dónde volvió a crecer la vivienda vacacional, y se gana más o solo hay más oferta?

**Estado:** modelo, pruebas y exportación listos. La web y los gráficos van aparte.
**Datos:** la fecha y la versión vigentes están en `exportado/fuente.json`.

## Ejecutar

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python src\ingesta.py
.venv\Scripts\python src\construir.py              # modelo, pruebas y exportación
.venv\Scripts\python src\construir.py --explorar   # además, el informe de calidad
```

## Hallazgos y sus datos

Cada consulta de `sql/hallazgos/` genera un CSV y un JSON con el mismo nombre en `exportado/`.

| Consulta | Responde a |
|---|---|
| `h1_evolucion` | ¿Volvió a crecer en Canarias? Serie mensual de Canarias e islas desde 2019 |
| `h2_donde_crece` | ¿Dónde crece y dónde baja, y se gana más? Por municipio |
| `h3_precio_o_noches` | ¿La mejora sale del precio o de las noches? Canarias, islas y municipios |
| `cifras_clave` | Los números para titulares y textos |
| `municipios` | Los 88 municipios y si llegan al mínimo para compararlos |

El JSON lleva dentro el periodo, la fuente con su fecha, la descripción de cada columna y los avisos. El CSV lleva solo los datos: al publicarlo, acompáñalo de `fuente.json`.

**Para citar:** usa `cita` o `cita_corta` de `fuente.json`. El ISTAC obliga a nombrar la fuente y la fecha de actualización, y prohíbe dar a entender que apoya el trabajo.

**Para añadir un hallazgo:** crea un `.sql` en `sql/hallazgos/` con una sola consulta y las etiquetas `@titulo`, `@pregunta`, `@periodo` y una `@columna` por columna. No hay que tocar Python.

## Actualización

`.github/workflows/actualizar.yml` mira a diario del 17 al 28 de cada mes y guarda los cambios. Si falla `05_saltos_nuevos`, revisa el mes: si el salto es del ISTAC, apúntalo en `referencia/saltos_conocidos.csv`.

## Fuente

Operación `C00065A` (Encuesta de Alojamiento Turístico), que incluye la Estadística Experimental de Vivienda Vacacional:

- `C00065A_000061`: viviendas, plazas, reservas, estancia media e ingresos.
- `C00065A_000062`: tarifa media diaria (ADR) por tamaño de la vivienda.

## Antes de citar una cifra

1. **«Disponible» no es «anunciada».** Es la vivienda reservada al menos una vez en el mes o en el anterior. Si baja la demanda, baja la «oferta».
2. **Salto en octubre de 2025.** La estancia media sube un 31 % en un mes, en los 63 municipios con 100 viviendas o más. No se compara nada de antes con nada de después en noches o precio.
3. **Mayo-agosto de 2026 está revisado.** La v1.30 subió las viviendas entre un 7 % y un 15 %.
4. **Salto en agosto de 2026.** Las viviendas suben un 9,6 % en un mes y en 55 de 57 municipios; entre 2022 y 2025 subían en torno al 1 %, aunque de 2019 a 2021 subieron entre un 6 % y un 7 %. Puede ser captura de datos y no mercado. Sin confirmar con el ISTAC.
5. **Ingresos en miles de euros.** Hasta la v1.34 los valores venían en euros aunque la etiqueta decía miles.
6. **Euros corrientes.** No se ha descontado la inflación.

## Estructura

- `src/ingesta.py`: API a `data/raw/`, un CSV por versión.
- `src/construir.py`: ejecuta el modelo, las pruebas y la exportación.
- `sql/modelo/`, `sql/pruebas/`, `sql/hallazgos/`, `sql/exploracion/`.
- `src/vista_previa.py`: página local con gráficos en `vista-previa/index.html`; no se publica.
- `referencia/saltos_conocidos.csv`: saltos de la serie, anotados a mano.
- `exportado/`: lo que consumen la web y los gráficos.
- `docs/decisiones-sql.md`: el porqué de cada decisión.

