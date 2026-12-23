# Canary Islands holiday-rental observatory

Where are holiday rentals concentrated in the Canary Islands, are they growing again, and do they earn more or is there just more supply? This project answers with official open data, a Bronze/Silver/Gold pipeline in DuckDB and SQL, and checks that stop publication when the data looks wrong.

**[See the published analysis](https://hbtdata.es/datos/vivienda-vacacional/)** (in Spanish)

![Registered holiday rentals per 1,000 inhabitants, top 12 municipalities](docs/img/registered-per-1000.png)

## Problem statement

Public debate mixes three different things: homes that are *registered*, homes that are *available*, and homes that are *occupied*. Two public bodies measure them separately, with different municipality names and codes, and with breaks in the series. This project puts them side by side without confusing them.

## Results

Register as of 23 December 2026; bookings up to November 2026. The [`exportado/`](exportado) files hold the current figures.

- **71,706 registered homes.** Eight of the 88 municipalities hold half of them.
- **La Oliva (Fuerteventura) has the highest density:** 168 registered homes per 1,000 inhabitants, against 32 in the Canary Islands as a whole.
- **Holiday rentals declare 82 places for every 100 in open hotels and apartments.** In La Palma, La Gomera and El Hierro they declare more than hotels and apartments together.
- **Supply is flat and each home earns more.** In October and November 2026 there were 0.6 % fewer homes with recent bookings than a year earlier, and revenue per home was 11.0 % higher, in current euros.
- **Density goes with hotel supply.** Spearman 0.68, but only across the 21 municipalities with complete data. It is an association, not a cause.

![Holiday rentals with recent bookings, monthly since 2019](docs/img/available-homes.png)

## Data sources

| Source | Used for | Type |
|---|---|---|
| [ISTAC](https://datos.canarias.es/api/estadisticas/), experimental holiday-rental statistics | Homes with bookings, nights, revenue | Official statistic |
| [General Tourism Register](https://datos.canarias.es/catalogos/general/dataset/establecimientos-extrahoteleros-de-tipologia-vivienda-vacacional-inscritos-en-el-registro), Gobierno de Canarias | Registered homes and places | Official register |
| ISTAC, population | Homes per 1,000 inhabitants | Official statistic |
| ISTAC, Tourist Accommodation Survey | Hotel and apartment places | Official statistic |

All four download automatically. Granularity, frequency and limits of each one: [data dictionary](docs/data-dictionary.md).

## Tech stack

Python 3.12+, DuckDB, SQL, pytest, Ruff and GitHub Actions. Matplotlib only for the charts above.

## Architecture

```mermaid
flowchart LR
  A[ISTAC API] --> E[(Bronze)]
  B[Tourism register] --> E
  E --> F[(Silver)] --> G[(Gold)] --> Q{12 SQL checks}
  Q -- pass --> X[CSV + JSON]
  Q -- fail --> S[Nothing is published]
```

Layers, lineage and the reason for each decision: [docs/arquitectura.md](docs/arquitectura.md).

## Data workflow

1. **Bronze.** Downloads the originals untouched and records URL, version, dates and SHA-256.
2. **Silver.** Sets types, maps names to official codes, removes duplicate registrations and drops names and addresses.
3. **Gold.** Builds the fact tables, the territory dimension and the indicators.
4. **Checks.** Each file in `sql/pruebas/` is a query that must return no rows.
5. **Export.** Each query in `sql/hallazgos/` becomes a CSV and a self-described JSON.

A monthly GitHub Actions job repeats all of it and commits only if something changed.

## Key features

- **Catches breaks in the series.** An unexplained jump across municipalities blocks publication until someone reviews it.
- **Catches unit changes.** Revenue switched from euros to thousands once; the check compares it with a second official dataset.
- **Builds a history the source does not keep.** The register only shows today, so one snapshot per month is stored.
- **Splits revenue growth into price and nights**, with no unexplained remainder (LMDI decomposition).
- **Handles real data problems:** 87 repeated identifiers, 23,784 homes at coordinates 0,0 and one municipality with a different code in each dataset. See [`r5_calidad_registro.csv`](exportado/r5_calidad_registro.csv).

## Installation and execution

```bash
git clone https://github.com/henry94bt/observatorio-vv-canarias.git
cd observatorio-vv-canarias
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pip install -e . --no-deps

python -m observatorio_vv todo     # download, build, check and export
pytest                             # offline, with synthetic data
```

The download is about 50 MB. The database is created at `data/vv.duckdb`; try it with the [example queries](docs/example-queries.sql).

Running it on another day downloads that day's register, but the snapshot already stored for a month does not change.

## Project structure

```
src/observatorio_vv/   sources, ingestion, build, export and command line
sql/silver, sql/gold   transformations
sql/pruebas            data checks
sql/hallazgos          one query per finding
sql/exploracion        data profiling
referencia/            known breaks and municipality aliases, reviewed by hand
historico/             monthly register snapshots and their lineage
exportado/             published results
tests/                 pytest, with a small synthetic archipelago
docs/                  architecture, data dictionary, SQL decisions
```

Code comments and column names are in Spanish.

## Limitations

- **Registered is not active.** In nine municipalities there are more homes with bookings than registered ones. The data does not say why.
- **No past for the register.** Its evolution can only be studied from December 2026 onwards.
- **Two unconfirmed breaks** in the ISTAC series, in October 2025 and August 2026. They are listed in [`saltos_conocidos.csv`](referencia/saltos_conocidos.csv) and shown with the results.
- **Current euros.** Inflation is not discounted.
- **Municipal hotel data is partial**, because of statistical confidentiality.

## Future improvements

- Evolution of the register, once there are enough snapshots.
- Revenue in constant euros.
- Housing stock per municipality, to measure holiday rentals against homes and not only against people.

## Licence and attribution

Code under the [MIT licence](LICENSE). Data: Instituto Canario de Estadística (ISTAC) and Gobierno de Canarias, under their [own](https://www.gobiernodecanarias.org/istac/aviso_legal.html) [terms](https://datos.canarias.es/portal/aviso-legal-y-condiciones-de-uso). Neither takes part in this project or endorses it.
