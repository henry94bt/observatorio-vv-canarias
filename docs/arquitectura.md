# Architecture

```mermaid
flowchart LR
  subgraph Sources
    A[ISTAC API<br/>holiday rentals]
    B[ISTAC API<br/>population]
    C[ISTAC API<br/>hotel and apartment places]
    D[Gobierno de Canarias<br/>tourism register]
  end
  A & B & C & D --> E[(Bronze<br/>original files + manifest)]
  E --> F[(Silver<br/>typed, mapped, deduplicated)]
  H[historico/<br/>monthly register snapshots] --> G
  F --> G[(Gold<br/>facts, dimension, indicators)]
  G --> Q{12 SQL checks}
  Q -- all pass --> X[exportado/ CSV + JSON]
  Q -- all pass --> H
  Q -- any fails --> S[stop: nothing is written]
```

| Layer | Where | What it guarantees |
|---|---|---|
| Bronze | `data/bronze/` | Untouched originals. `manifiesto.json` records URL, version, source date, download date, size and SHA-256 |
| Silver | schema `silver` | Explicit types, one code per municipality, one row per registration. No names or addresses |
| Gold | schema `gold` | Documented grain, indicators ready to query |

## Decisions

**Bronze is not in Git.** The register file lists the address of every home. It is public, but republishing it adds nothing to the analysis. What is versioned is its SHA-256 and the monthly totals by municipality, in `historico/`.

**The pipeline builds the register's history itself.** The source only publishes today's picture, with no registration dates. The first snapshot of each month is stored and never replaced, so later downloads in the same month do not change results.

**Snapshots are saved last.** A download that fails a check never enters the series.

**`CAST`, not `TRY_CAST`.** An unexpected value stops the load instead of becoming a silent null.

**Confidential is not zero.** ISTAC hides some municipal hotel figures. Those municipalities get no 12-month average.

**DuckDB and plain SQL files.** About 50 MB of input fits on a laptop. A cloud warehouse, Airflow or Docker would add moving parts and solve no problem this project has.

The reasoning behind the SQL (in Spanish) is in [decisiones-sql.md](decisiones-sql.md).
