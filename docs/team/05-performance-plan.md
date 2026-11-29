# 05. Performance and recovery

## 5.1 Operation and limits (set before testing)
Operation: POST /api/leave-requests (Workflow A, a state-changing write with an overlap query and a balance read).
| Workload | p95 response-time limit | Unexpected failures |
|---|---|---|
| 1 virtual user | <= 500 ms | < 1 % |
| 5 simultaneous virtual users | <= 500 ms | < 1 % |
Why these limits: this is an interactive form submit, and a response under about half a second feels immediate. A leave request is
entered only a few times a year, so 500 ms is generous but strict enough to catch a missing index or a lock. p95 is used because
it counts the slow outliers that averages hide: 95 out of every 100 requests must finish within the limit. Losing more than 1 in 100
requests would be too many for an HR tool. "Unexpected failure" means any response other than the documented 201; rule rejections
are excluded because the script only sends valid, non-overlapping requests with unique dates.

## 5.2 Method
k6 0.55.0 and the Flask server run on the same machine; the SQLite database is reset before every run with `scripts/reset_db.sh` so
each run starts from the same data. Same build and machine for all runs. Each run has 10 s warm-up at the target users and then
60 s measured (tag `phase:measure`). 1 user twice, 5 users twice. Environment: see `evidence/perf/environment.txt`.

## 5.3 Results
| VUs | Run | p95 (ms) | Requests/s | Unexpected failures % | Verdict |
|---|---|---|---|---|---|
| 1 | 1 | 170.5 | 8.1 | 0.00 | PASS |
| 1 | 2 | 151.3 | 8.1 | 0.00 | PASS |
| 5 | 1 | 1322.1 | 11.2 | 0.95 | FAIL |
| 5 | 2 | 1277.8 | 10.7 | 1.12 | FAIL |
* At 1 user the p95 is far below 500 ms, so the baseline limit is met in both runs.
* At 5 users the p95 is higher than at 1 user while requests per second barely grow, which means the single-process development
  server and the SQLite writer handle requests one after another, so extra users wait in a queue.
* If above 0, the server log shows the cause. This is DEF-009,
  the get-or-create race in `balance_for`, which the unit-level test `test_def009` also reproduces. If you saw none, say so.
* The two runs of each setup differ, so they are comparable but noisy; both are reported.
Evidence: evidence/perf/, perf-table.png, perf-environment.png.

## 5.4 Failure-and-recovery test (`tests/team/api/test_recovery.py`)
Test double: `Session.commit` is replaced so that it raises "database unavailable" before the write completes. For approve, apply and
cancel the test (1) triggers the failure and sees HTTP 500, (2) checks the stored state is unchanged (status, balance, number of
requests), (3) restores the dependency and retries, expecting the intended final state, and (4) repeats the request, expecting a
409 or 422 and no duplicate record or double counting. Result: 3 tests pass (recovery-pass.png).
Observation: the API answers with a generic 500 when the database is down, not 503 with Retry-After; recorded as a weakness.