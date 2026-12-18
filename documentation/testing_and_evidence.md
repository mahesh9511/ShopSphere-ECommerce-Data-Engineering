# Testing and evidence

## What was tested and how
| Area | Test | Result |
| --- | --- | --- |
| Data generation | `validate.py` checks keys, row counts, defect counts | Passed |
| Bronze | Row counts per file vs source; corrupt `payments.csv` fails on purpose and is logged | Passed |
| Silver | Counts after each batch; quarantine total 1,244; SCD2 history checks | Passed |
| Pipeline | Test A (no batches), B (one batch), C (two batches), D (nothing new, nothing reprocessed) | Passed |
| Failure path | Wrong parameter made a batch fail: retries ran, `Fail1` ended the run as Failed | Behaved as designed |
| Gold | 35 automated checks (keys, duplicates, orphans, NULL flags, totals) | All passed |
| Warehouse | Load validation (13 row counts, 4 money totals, 25 orphan checks) and Q01, Q03, Q12, Q15, Q19 matched Gold | Matched |
| Power BI | Card values compared with SQL (see below) | Checked by the author |

## Reference numbers (should match everywhere)
| Item | Value |
| --- | --- |
| Net revenue (all years) | 10,121,702.65 |
| Orders | 47,562 |
| Units sold | 145,813 |
| Average order value | 212.81 |
| Gross margin % | 32.69% |
| Current customers | 10,080 |
| Payment success rate | 87.94% |
| Cancellation rate | 6.54% |
| On-time delivery % | 82.27% |
| Return rate | 4.22% |

## Evidence to capture before the Fabric trial ends (about 11 January 2027)
Save these in `documentation/images/`. After the trial the workspace is gone, so these screenshots are the proof.
1. Workspace item list (lakehouse, warehouse, notebooks, pipeline)
2. Lakehouse tables for bronze, silver, gold, audit, quarantine
3. Pipeline canvas and a Succeeded run with the Output of each activity
4. The Failed run with retries (if you still have it in run history)
5. `audit.pipeline_log` query result
6. Gold notebook output "All 35 Gold checks passed"
7. Warehouse table list and the `03_validate_load` results
8. One or two analytics query results (Q01, Q15)
9. Power BI Model view (relationships) and the five report pages (already in `images/`)
