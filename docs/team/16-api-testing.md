# 16. API and integration testing

## 16.1 Scope, approach and environment
Both workflows (apply for leave; review and cancel) are tested over HTTP with Flask's in-process test client and a fresh
in-memory SQLite database per test (`sqlite://`), using pytest 9.2.0 on Python 3.12.3. "Today" is frozen to 2027-03-10 so date
rules are deterministic. Test setup inserts requests directly in the database (bypassing API rules) so each test starts in an
exact state. Inputs are tested with equivalence partitioning (EP) and 3-point boundary value analysis (BVA) from generated
data (see 17-test-data-generation.md); rules, state changes, repeated requests and the shared record
`LeaveBalance.used_days` are tested with hand-written tests. We also checked the running server on 2026-11-29 (section 16.7).

## 16.2 Results
| Check | Result |
|---|---|
| `python -m pytest tests/team/api` | 236 passed (apply 62, review 37, cancel 30, read endpoints 26, list-filter strictness 7, generated 71, recovery 3) |
| `python -m pytest tests/team/api/test_generated.py` | 71 passed in 5.24 s |
| `python -m pytest tests/team/defects --runxfail` | 6 failed: DEF-001 (2), DEF-002 (3), DEF-009 (1). The failures are the defects. |

## 16.3 Operations and coverage criteria
Operations: applyLeave (POST /api/leave-requests), listLeave (GET /api/leave-requests), getRequest (GET /api/leave-requests/{id}),
reviewLeave (POST .../review), cancelLeave (POST .../cancel), getBalances (GET /api/leave-balances), leaveTypes (GET /api/leave-types).
| Criterion | How it is met |
|---|---|
| Operation | all 7 operations have tests |
| HTTP method | GET and POST |
| Status code | every documented code has a test (16.4) |
| Input (EP and BVA) | all 11 inputs of the 4 generated operations, 71 generated cases; path ids by hand (404 tests) |
| Response body | `test_apply_response_body_has_expected_fields` checks the exact field set of a 201; balances and status are read back |
| Authentication and roles | no token, garbage token, inactive user, employee vs admin, owner vs other employee, on all operations |
| Sequence and state | `test_state_transition_matrix`: 4 allowed and 8 disallowed transitions |

## 16.4 Status-code coverage
| Operation | Code | Test |
|---|---|---|
| applyLeave | 201 | `test_apply_success_creates_pending_request`, `test_apply_response_body_has_expected_fields` |
| | 400 | `test_apply_body_must_be_json_object`, `test_apply_non_json_body` |
| | 401 | `test_apply_requires_authentication` |
| | 404 | `test_apply_leave_type_id_partitions` (ids 4 and 9999), generated case `maximum_above` |
| | 422 | `test_apply_reason_length_boundaries`, `test_apply_balance_boundary`, `test_apply_start_date_boundary`, generated cases |
| listLeave | 200 | `test_employee_sees_only_own_requests`, `test_admin_sees_all_requests` |
| | 400 | `test_list_invalid_numeric_filters`, generated `status` case |
| | 401 | `test_missing_and_garbage_token`, `test_inactive_or_deleted_user_token_is_rejected` |
| getRequest | 200, 404 | `test_owner_admin_can_view_but_other_employee_gets_404` |
| | 401 | `test_read_endpoints_require_authentication` |
| reviewLeave | 200 | `test_pending_to_approved_updates_status_and_shared_balance` |
| | 400 | `test_review_non_json_body` |
| | 401 | `test_review_requires_authentication` |
| | 403 | `test_review_decision_table` |
| | 404 | `test_review_unknown_request_is_404` |
| | 409 | `test_disallowed_review_from_final_states` |
| | 422 | `test_review_invalid_decision`, `test_reject_requires_note`, `test_approve_balance_boundary` |
| cancelLeave | 200 | `test_cancel_pending_does_not_change_balance`, `test_cancel_approved_restores_balance` |
| | 401 | `test_cancel_requires_authentication` |
| | 403 | `test_admin_cannot_cancel_someone_elses_request` |
| | 404 | `test_cancel_unknown_request_404` |
| | 409 | `test_cancel_twice_is_rejected_no_double_refund`, `test_cancel_start_date_boundary` |
| getBalances | 200 | `test_balances_default_year_and_three_types` |
| | 400 | `test_balances_invalid_params` |
| | 401 | `test_read_endpoints_require_authentication` |
| | 403, 404 | `test_balances_user_id_permissions` |
| leaveTypes | 200 | `test_leave_types_endpoint` |
| | 401 | `test_read_endpoints_require_authentication` |
Gap found and closed during this work: 401 was not tested for getBalances, leaveTypes and getRequest; the parametrised test
`test_read_endpoints_require_authentication` was added.

## 16.5 Rules, transitions, repeated requests and the shared record
| Requirement | Tests |
|---|---|
| Rule rejections | `test_apply_balance_boundary`, `test_apply_start_date_boundary`, `test_apply_calendar_year_boundary`, `test_apply_weekend_only_rejected`, `test_reject_requires_note`, `test_approve_balance_boundary` |
| Invalid transitions | `test_state_transition_matrix`, `test_disallowed_review_from_final_states` |
| Repeated requests, no duplicates | `test_apply_repeated_request_is_rejected_no_duplicate`, `test_repeated_approve_does_not_double_count`, `test_cancel_twice_is_rejected_no_double_refund` |
| Read-back after success | `test_pending_to_approved_updates_status_and_shared_balance`, `test_cancel_approved_restores_balance`, `test_balances_reflect_approval` |
| Read-back after rejection | `test_apply_rejection_leaves_shared_record_unchanged`, `test_pending_to_rejected_does_not_touch_balance`, `test_approve_fails_when_balance_consumed_by_another_approval` |
| Failure and recovery | `test_approve_survives_database_outage_without_double_counting`, `test_apply_survives_database_outage_without_duplicate_records`, `test_cancel_survives_database_outage_and_refunds_once` |

## 16.6 Cross-workflow checks
Applying creates a pending request and leaves `used_days` unchanged. Approving raises `used_days` by the request's days.
A second approval that would exceed the balance is rejected (422) and leaves the first result unchanged. Cancelling an
approved request restores the days exactly once; cancelling again is rejected (409) with no second refund. Every one of
these tests reads the balance and the status back from the database afterwards.

## 16.7 Live check against the running server (2026-11-29, Werkzeug 3.1.9)
Logged in as the demo employee (token received), `GET /api/leave-balances` returned 200 with the three balances, and the same
request without a token returned 401. The two weaknesses below were reproduced with curl.

## 16.8 Endpoint weaknesses
| ID | Endpoint | Weakness | Evidence | Impact | Recommended fix |
|---|---|---|---|---|---|
| W1 (DEF-001) | POST /api/leave-requests | `leave_type_id: 1e400` returns HTTP 500 | curl: 500 INTERNAL SERVER ERROR at 12:02:07 UTC; `test_def001` fails with `--runxfail` | crash on crafted input | catch `OverflowError` in `Validator.integer` |
| W2 (DEF-002) | POST /api/leave-requests | dates `20261214` and `2027-W11-1` are accepted | curl: 201 CREATED at 12:02:38 UTC; `test_def002` fails with `--runxfail` | undocumented formats accepted | strict `YYYY-MM-DD` pattern and string type check |
| W3 (DEF-009) | POST /api/leave-requests, GET /api/leave-balances | two first requests for the same user, type and year can both insert the balance row | `test_def009` fails with `IntegrityError: UNIQUE constraint failed: leave_balances.user_id, leave_type_id, year`; seen as HTTP 500 under 5 users | user-visible 500 on first use of a year | savepoint around the insert, re-query on conflict |
| W4 (DEF-005) | POST .../cancel | apply allows start = today, cancel refuses start = today | `test_cancel_start_date_boundary` | inconsistent rule | agree one rule and document it |
| W5 | GET /api/leave-balances | a read with any `year` creates and commits balance rows (`leaves.py` lines 74 to 76) | source review and `test_balances_explicit_year_creates_defaults` | writes on a read, unbounded row growth | do not persist on read; bound `year` |
| W6 | GET /api/leave-requests | out-of-range `page` and `per_page` are clamped silently | generated BVA cases | caller cannot tell the value was changed | return 400 or document the clamping |

## 16.9 Evidence
`docs/team/evidence/api/`: live-api-check.png, spec-and-generator.png, generated-tests-pass.png, api-tests-pass.png,
defects-runxfail.png, curl-def001-500.png, curl-def002-201.png, regen-demo.png.