# Pipeline design: `pl_shopsphere_daily`

One parameterised Fabric pipeline runs the whole platform. Each run finds the batches that are not processed yet, loads them in date order and rebuilds Gold when something new arrived.

```mermaid
flowchart TD
    A[nb_30_find_batches] -->|list of new batch dates| B{ForEach batch, one at a time}
    B --> C[nb_01_bronze_ingest]
    C --> D[nb_11_silver_cdc_scd2]
    D --> E[nb_10_silver_clean]
    E --> F[nb_31_log_step: batch SUCCESS]
    B -->|on fail| X[nb_31_log_step: FAILED] --> Y[Fail activity]
    B --> G{any new batch?}
    G -->|yes| H[nb_20_gold_build]
    H --> I[nb_31_log_step: gold SUCCESS]
    G -->|no| Z[finish]
```

## Parameters
| Pipeline parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| max_batches | Int | 10 | Most batches one run will take. Use 0 to test the wiring without loading anything. |

## How it behaves
| Topic | Design |
| --- | --- |
| Incremental loading (watermark) | `audit.pipeline_log` holds one SUCCESS row per finished batch. A batch folder in the landing zone without that row is pending. The newest SUCCESS row is the high-water mark. |
| Order | Batches run oldest first. `nb_11` refuses to run if an earlier batch is not done. |
| Retries | Every notebook activity: 2 retries, 60 seconds apart, 1 hour timeout. |
| Reruns | Each notebook is idempotent: Bronze skips loaded files, Silver merges only newer rows, history ignores changes it already holds, Gold is rebuilt in full. |
| Run correlation | Every notebook receives `@pipeline().RunId`, so `audit.ingestion_log`, `audit.silver_log`, `audit.gold_log` and `audit.pipeline_log` can be joined on `run_id`. |
| Failure | A failed batch gets no SUCCESS row, so the next run retries it. The pipeline ends in Failed. |
| Cost | No schedule is enabled. A run with nothing new only starts one Spark session. |

## Where to look when a run fails
1. Fabric Monitor: which activity failed and its error message.
2. `audit.pipeline_log`: which batch and step.
3. `audit.ingestion_log`, `audit.silver_log` or `audit.gold_log` filtered by the same `run_id`: the file, table or rule behind the failure.
4. `quarantine.rejected_rows`: rows rejected by validation, with the reason.

The pipeline itself lives in the Fabric workspace. This file documents it; it is not exported automatically.
