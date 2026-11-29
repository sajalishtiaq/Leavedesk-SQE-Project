# 12. White-box testing: coverage, MCC and MC/DC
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


## 12.2 Critical module and method

**Critical module:** the review decision in `review_leave_request` (`backend/app/api/leaves.py`) and the balance check in
`approve_request` (`backend/app/services.py`). They decide whether `LeaveBalance.used_days` changes, so they carry the
highest risks (PR1 balance integrity, PR2 authorization, PR4 state machine).

**Method.** Multiple Condition Coverage (MCC) lists all 2^n combinations of the n atomic conditions of a decision. MC/DC
(unique-cause form) is then taken from the MCC table: for every condition we pick two rows that differ **only** in that
condition and give **different outcomes**, which shows that the condition alone can change the decision. MC/DC needs
n + 1 tests instead of 2^n. The hand-derived tables are in `evidence/whitebox/mcc-mcdc-paper-1.jpg` (and `-2.jpg`).

## 12.3 Decision D1: review is allowed (`leaves.py` lines 224, 241, 243)

| Symbol | Condition | Code line | Failure result |
|---|---|---|---|
| A | `reviewer.is_admin` | 224 | 403 "Admin access is required." |
| B | `leave_request.status == "pending"` | 241 | 409 "Only pending requests can be reviewed." |
| C | `leave_request.user_id != reviewer.id` (not own request) | 243 | 403 "You cannot review your own leave request." |

Decision: review allowed = A AND B AND C. The conditions are separate `if` statements checked in the order A, then input
validation and request lookup, then B, then C (assumption AS-4). When one fails the later ones are not evaluated.

**MCC table (all 8 combinations).** Test: `test_review_decision_table[A-B-C-status]` in `tests/team/api/test_review.py`.

| # | A | B | C | Outcome | Decided at | Test id |
|---|---|---|---|---|---|---|
| 1 | F | F | F | 403 | line 224 | `[False-False-False-403]` |
| 2 | F | F | T | 403 | line 224 | `[False-False-True-403]` |
| 3 | F | T | F | 403 | line 224 | `[False-True-False-403]` |
| 4 | F | T | T | 403 | line 224 | `[False-True-True-403]` |
| 5 | T | F | F | 409 | line 241 | `[True-False-False-409]` |
| 6 | T | F | T | 409 | line 241 | `[True-False-True-409]` |
| 7 | T | T | F | 403 | line 243 | `[True-True-False-403]` |
| 8 | T | T | T | 200 (approved) | none | `[True-True-True-200]` |

Reading the table: rows 1 to 4 have the same outcome because A fails first and B and C are never evaluated; rows 5 and 6
likewise (B fails first). So only four distinct paths exist in the code: A fails, B fails, C fails, all pass. All 8
rows are still run, which gives full MCC.

**MC/DC pairs (unique cause), taken from the MCC table:**

| Condition | Pair (rows) | Values that stay fixed | Outcome changes | Why this proves independence |
|---|---|---|---|---|
| A | 8 and 4 | B = T, C = T | 200 to 403 | only the admin flag differs |
| B | 8 and 6 | A = T, C = T | 200 to 409 | only the status differs |
| C | 8 and 7 | A = T, B = T | 200 to 403 | only ownership differs |

**Minimal MC/DC test set (n + 1 = 4 tests):** rows 8, 4, 6 and 7.

```bash
python -m pytest -v \
  "tests/team/api/test_review.py::test_review_decision_table[True-True-True-200]" \
  "tests/team/api/test_review.py::test_review_decision_table[False-True-True-403]" \
  "tests/team/api/test_review.py::test_review_decision_table[True-False-True-409]" \
  "tests/team/api/test_review.py::test_review_decision_table[True-True-False-403]"
```

Result: 4 passed. Rows 1, 2, 3 and 5 are not needed for MC/DC but are kept for MCC.

## 12.4 Decision D2: balance check in `approve_request` (`services.py` line 104)

| Symbol | Condition | Code line |
|---|---|---|
| D | `balance.remaining_days < leave_request.days` | 104 |

D is a single atomic condition, so MCC and MC/DC both need 2 tests: D = T (not enough balance, returns the error and nothing
changes) and D = F (enough balance, `used_days` is increased). Because D is a boundary (BR1) it is also tested with 3-point
BVA around `remaining = days`.

| Case | remaining_days | days | D | Expected | Test |
|---|---|---|---|---|---|
| below limit | 2 | 3 | T | error, status stays `pending`, `used_days` unchanged | `test_approve_rejected_when_not_enough_balance`, `test_approve_balance_boundary[2-422]` |
| at limit | 3 | 3 | F | approved | `test_approve_exact_remaining_is_allowed`, `test_approve_balance_boundary[3-200]` |
| above limit | 4 | 3 | F | approved | `test_approve_balance_boundary[4-200]` |

The MC/DC pair is (below limit, at limit): the only difference is `remaining_days` against `days`, and the outcome changes.
Side effects (status, reviewer, note, timestamp, `used_days += days`) are asserted in `test_approve_updates_balance_and_status`.

## 12.5 Decision D3: a rejection needs a note (`leaves.py` line 234)

| Symbol | Condition |
|---|---|
| E | `decision == "reject"` |
| F | `not note` (empty, missing or blank) |

Outcome = a validation error on `note` (HTTP 422).

| # | E | F | Outcome | Test |
|---|---|---|---|---|
| 1 | T | T | 422 | `test_reject_requires_note` (note = None, "", "   ") |
| 2 | T | F | 200 rejected | `test_pending_to_rejected_does_not_touch_balance` |
| 3 | F | T | 200 approved | `test_approve_without_note_is_allowed` |
| 4 | F | F | 200 approved | `test_pending_to_approved_updates_status_and_shared_balance` |

MC/DC (n + 1 = 3 tests): E is shown by rows 1 and 3 (F = T, outcome 422 to 200); F is shown by rows 1 and 2 (E = T,
outcome 422 to 200). Row 4 is only needed for MCC.

## 12.6 Summary

| Decision | Conditions | MCC cases | MC/DC tests | All executed and passing |
|---|---|---|---|---|
| D1 review allowed (BR2) | 3 | 8 | 4 | yes |
| D2 balance check (BR1) | 1 | 2 | 2 | yes |
| D3 reject needs note (BR2) | 2 | 4 | 3 | yes |

Statement and branch coverage of the three business-logic files is 100 % (344 statements, 122 branches), see
`evidence/whitebox/Screenshot 2026-11-29 024200.png`. The cancel decision (BR4: owner AND status in pending/approved AND
start after today) is covered by the 8-row table in `test_cancel_decision_table`.