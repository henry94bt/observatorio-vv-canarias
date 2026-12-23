# Data dictionary

**Type** tells official figures from what this project computes: *official* is copied as published, *derived* is cleaned or added up, *calculated* is an indicator of this project. There are no estimates.

Column names are in Spanish because the data and its main users are.

## Sources

| Source | Dataset | Granularity | Frequency | Automated | Main limitation |
|---|---|---|---|---|---|
| ISTAC, experimental holiday-rental statistics | `C00065A_000061`, `C00065A_000062` | Municipality, month | Monthly | Yes | Only sees homes with bookings. Past months get revised |
| Gobierno de Canarias, General Tourism Register | [Holiday homes](https://datos.canarias.es/catalogos/general/dataset/establecimientos-extrahoteleros-de-tipologia-vivienda-vacacional-inscritos-en-el-registro) | Home | Updated often; frequency not stated | Yes | Snapshot only, no registration dates. A third has no coordinates |
| ISTAC, population from the municipal register | `C00025A_000002` | Municipality, year | Yearly | Yes | Counts registered residents, not tourists |
| ISTAC, Tourist Accommodation Survey | `C00065A_000001`, `C00065A_000002` | Municipality, month | Monthly | Yes | Open establishments only. Some municipalities are confidential |

## Gold

### `dim_territorio`: one row per territory

| Column | Type | Meaning |
|---|---|---|
| `territorio_id` | official | INE municipality code, or ISTAC island code |
| `nombre`, `isla` | official | Name and island |
| `nivel` | derived | `canarias`, `isla`, `municipio` or `desconocido` |

### `fct_vv_mensual`: one row per territory and month

Mixes the Canary Islands, islands and municipalities. Always filter by `nivel` before adding up.

| Column | Type | Meaning |
|---|---|---|
| `viviendas` | official | Homes booked at least once in the month or the previous one |
| `viviendas_reservadas`, `plazas`, `noches` | official | Homes booked, places, booked nights |
| `ingresos_eur` | derived | Revenue in current euros (published in thousands) |
| `estancia_media`, `tasa_reservada`, `noches_por_vivienda_istac`, `adr_istac` | official | Ratios published by ISTAC, used for cross-checks |
| `ingreso_por_vivienda`, `noches_por_vivienda`, `eur_por_noche` | calculated | Ratios of this project |

### `fct_registro_municipio`: one row per municipality and snapshot

| Column | Type | Meaning |
|---|---|---|
| `fecha` | official | Date of the source file |
| `municipio_id` | derived | INE code, matched by name |
| `viviendas`, `plazas` | derived | Registered homes without duplicates, and the places they declare |

### `registro_procedencia`: one row per snapshot

Publication and download time, SHA-256, rows in the original file, homes after cleaning, URL.

### `agg_plazas_12m`: one row per territory and type

`plazas` (calculated): average places over the last 12 months in open hotels (`hotel`) or apartments (`apartamento`). Missing if any month is missing or confidential.

### `v_registro_actual`: latest snapshot by municipality, island and the Canary Islands

Adds `habitantes` (official) and `viviendas_por_1000_hab` (calculated).

### `v_comparativa`: last two months against the same months in previous years

Only territories with 100 homes or more in all three years. Percentages are calculated.

## Silver

| Table | Grain | Notes |
|---|---|---|
| `stg_observaciones` | dataset, version, territory, month, size band, measure | ISTAC data in long format |
| `stg_registro` | row of the original file | Keeps duplicates, flagged in `repeticion` |
| `registro_vivienda` | registration | Deduplicated by identifier, except malformed ones |
| `poblacion` | territory, year | |
| `plazas_turisticas` | territory, month, type | Keeps nulls and the confidentiality flag |
| `stg_territorios`, `municipio_por_nombre`, `stg_manifiesto` | | Lookups and lineage |

## Exports

Every file in `exportado/` describes its own columns, sources and caveats inside the JSON.
