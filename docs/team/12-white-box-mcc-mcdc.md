## 12.1a Scope of the coverage measurement and why

Measured on 2026-11-29 with `python -m coverage run --rcfile=/dev/null --branch --source=backend/app -m pytest`
followed by `python -m coverage report --rcfile=/dev/null`. This runs the same 326 tests but measures every file under
`backend/app` instead of only the three files in `.coveragerc`.

| File | Statements | Missing | Branches | Coverage | In the 100 % target? |
|---|---|---|---|---|---|
| `api/leaves.py` | 168 | 0 | 58 | 100 % | Yes |
| `services.py` | 65 | 0 | 30 | 100 % | Yes |
| `utils.py` | 111 | 0 | 34 | 100 % | Yes |
| `models.py` | 78 | 0 | 0 | 100 % | No, but fully covered anyway |
| `config.py` | 19 | 0 | 0 | 100 % | No, but fully covered anyway |
| `extensions.py` | 4 | 0 | 0 | 100 % | No, but fully covered anyway |
| `__init__.py` | 63 | 12 | 4 | 81 % | No |
| `api/dashboard.py` | 61 | 27 | 6 | 54 % | No |
| `api/auth.py` | 54 | 29 | 12 | 41 % | No |
| `seed.py` | 51 | 51 | 16 | 0 % | No |
| **Whole `backend/app`** | **674** | **119** | **160** | **82 %** | |

**Why the 100 % target covers three files only.** The business rules of our two workflows (applying for leave, and
reviewing or cancelling it) are the balance limit, the date rules, the overlap rule, the review decision, the cancel
decision and the status changes. They are implemented in `api/leaves.py` (the endpoints and their decisions),
`services.py` (balance, overlap and date validation) and `utils.py` (the input validators those endpoints use), so we
require 100 % statement and branch coverage for exactly these three files, and we reach it. The files below the target
contain no rule of these two workflows. `auth.py` handles registering, logging in and reading the current user;
`dashboard.py` only reads existing data to build the dashboard and team views; `__init__.py` wires the application together
(error handlers, health check, CLI commands); and `seed.py` is a script that loads demo data and is never served to users.
`models.py`, `config.py` and `extensions.py` hold data definitions and settings, and they are already at 100 % because
every test uses them. The lines left uncovered in the other four files are therefore wiring, authentication and read-only
reporting code, not rules that protect the shared record `LeaveBalance.used_days`. Those files are still exercised
indirectly, since the tests log in through `auth.py`, and their access rules are checked separately in the API, browser
and security tests, but we do not claim a 100 % white-box target for them.


## 12.1b The unused function and the rule-to-test mapping

**Unused function.** `utc_timestamp()` (`utils.py`, line 151) is the only place in the backend that has no caller: `grep -rn
"utc_timestamp" backend/app tests/team` finds its definition and the test that calls it (`test_utc_timestamp_is_iso_string`,
`tests/team/unit/test_utils.py`), and nothing else. We keep it inside the 100 % target and cover it with that direct test
instead of excluding it, so no line in the three measured files is uncovered. It is reported as a code-quality finding (dead code).

**Business rules and the tests that cover them** (rule numbers as in 01-test-basis.md):
| Rule | Where it is implemented | Tests |
|---|---|---|
| BR1 Balance limit (days <= remaining, never negative) | `services.py` `validate_leave_window` and `approve_request`; `models.py` `remaining_days` | `test_validate_balance_boundary_3_point`, `test_approve_exact_remaining_is_allowed`, `test_approve_rejected_when_not_enough_balance`, `test_remaining_days_never_negative`, `test_apply_balance_boundary`, `test_approve_balance_boundary`, `test_approve_fails_when_balance_consumed_by_another_approval`, `test_apply_rejection_leaves_shared_record_unchanged` |
| BR1 Input limits (reason 10..500, note <= 500) | `utils.py` validators, `api/leaves.py` | `test_text_min_length_boundary`, `test_text_max_length_boundary`, `test_apply_reason_length_boundaries`, `test_review_note_length_boundary` |
| BR2 Review decision (admin AND pending AND not own) | `api/leaves.py` `review_leave_request` (admin check, status check, ownership check) | `test_review_decision_table` (all 8 combinations) |
| BR3 State change (pending to approved, rejected or cancelled; approved to cancelled; final states) | `api/leaves.py` `review_leave_request` and `cancel_leave_request` | `test_state_transition_matrix`, `test_pending_to_approved_updates_status_and_shared_balance`, `test_pending_to_rejected_does_not_touch_balance`, `test_disallowed_review_from_final_states`, `test_repeated_approve_does_not_double_count`, `test_cancel_twice_is_rejected_no_double_refund` |
| BR4 Cancel decision (owner AND pending/approved AND start after today) | `api/leaves.py` `cancel_leave_request` | `test_cancel_decision_table` (all 8 combinations), `test_cancel_start_date_boundary`, `test_admin_cannot_cancel_someone_elses_request`, `test_cancel_approved_restores_balance`, `test_cancel_approved_never_makes_balance_negative`, `test_cancel_pending_does_not_change_balance` |
| BR5 Date rules (not in the past, end not before start, one calendar year, at least one working day) | `services.py` `validate_leave_window`, `working_days` | `test_validate_end_before_start`, `test_validate_crosses_year`, `test_validate_start_in_past`, `test_validate_start_today_is_allowed`, `test_validate_no_working_days`, `test_working_days`, `test_working_days_end_before_start_is_zero`, `test_apply_start_date_boundary`, `test_apply_calendar_year_boundary`, `test_apply_weekend_only_rejected`, `test_apply_end_before_start` |
| BR6 Overlap | `services.py` `overlapping_request`, used in `validate_leave_window` | `test_validate_overlap`, `test_overlap_boundaries`, `test_overlap_only_counts_pending_and_approved`, `test_overlap_ignores_other_users`, `test_overlap_exclude_id_skips_the_request_itself`, `test_apply_overlap_boundaries`, `test_apply_overlap_depends_on_existing_status`, `test_apply_overlap_is_per_employee`, `test_apply_repeated_request_is_rejected_no_duplicate` |