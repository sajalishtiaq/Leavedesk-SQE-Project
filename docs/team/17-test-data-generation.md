# 17. Automated test-data generation

## 17.1 The specification
`api-spec/openapi.yaml` (OpenAPI 3.0.3) is written by hand because the upstream project has no spec. It describes the 5
operations whose inputs are tested and the constraints of each input, and it parses cleanly (`yaml.safe_load`). It documents
every status code the API returns, including 400 for a body that is not a JSON object and 401 for a missing or bad token.
Three vendor extensions carry facts OpenAPI cannot: `x-min-days-from-today` (date lower bound relative to today),
`x-above-max-status` (status returned above a maximum: 404 for an unknown leave type) and `x-clamp` (value is clamped, not rejected).

## 17.2 The generator
`python tools/gen_test_data.py` reads the spec and writes `tests/team/api/generated/cases.json`. Output on 2026-11-29:
`generated 71 cases (EP=41, BVA=30)`. For every input it produces:
- EP classes: one valid class and one invalid class for each violated constraint (missing, wrong type, below minimum, not in
  enum, bad date format, impossible date, empty, blank). Each invalid case changes exactly one field.
- 3-point BVA values (just below, exactly at, just above) for every numeric limit, string length limit and date lower bound.

## 17.3 Generated classes per input
| Input | EP classes | BVA points |
|---|---|---|
| apply `leave_type_id` (1 to 3) | valid, missing, string, boolean, below minimum | 0, 1, 2 and 2, 3, 4 |
| apply `start_date` | valid, missing, bad format, impossible date, empty | today-1, today, today+1 |
| apply `end_date` | valid, missing, bad format, impossible date, empty | start-1, start, start+1 |
| apply `reason` (10 to 500) | valid, missing, number, blank | lengths 9, 10, 11 and 499, 500, 501 |
| list `page` (min 1, clamped) | valid, string, boolean, below minimum | 0, 1, 2 |
| list `per_page` (1 to 50, clamped) | valid, string, boolean, below minimum | 0, 1, 2 and 49, 50, 51 |
| list `status` | valid, not in enum | none |
| review `decision` | valid, missing, not in enum | none |
| review `note` (max 500) | valid, number, blank | lengths 499, 500, 501 |
| balances `year`, `user_id` | valid, string, boolean | none (the spec sets no limits) |

## 17.4 How the tests use the generated data
`tests/team/api/test_generated.py` reads only `cases.json`. Each case becomes one test: a valid request with exactly one field
replaced by the case value, sent to the endpoint, with the status checked (success code if the case is valid, otherwise the
case's own status or 422/400). After apply and review the shared balance is read back (apply never consumes balance; review
consumes the request's days only on success). All 71 cases pass (71 passed in 5.24 s). The generator's default
`--today 2027-03-10` equals the frozen date in `tests/team/conftest.py`, so the date boundaries line up.

## 17.5 Changing two constraints and regenerating
`./scripts/demo_regen.sh` changes `reason.minLength` from 10 to 20 and `leave_type_id.maximum` from 3 to 5, regenerates, and
runs the generated tests against the unchanged application. Our output:
```
generated 71 cases (EP=41, BVA=30) -> /tmp/regen_demo/cases.json

Changed generated values (old -> new):
  leave_type_id  maximum_below        2                 valid=True  -> 4                 valid=True
  leave_type_id  maximum_at           3                 valid=True  -> 5                 valid=True
  leave_type_id  maximum_above        4                 valid=False -> 6                 valid=False
  reason         valid                'aaaaaaaaaaaaa... valid=True  -> 'aaaaaaaaaaaaa... valid=True
  reason         minLength_below      'aaaaaaaaa'       valid=False -> 'aaaaaaaaaaaaa... valid=False
  reason         minLength_at         'aaaaaaaaaa'      valid=True  -> 'aaaaaaaaaaaaa... valid=True
  reason         minLength_above      'aaaaaaaaaaa'     valid=True  -> 'aaaaaaaaaaaaa... valid=True

Running API tests against the UNCHANGED app with the regenerated data (expect failures = effect):
E        +  where 201 = <WrapperTestResponse streamed [201 CREATED]>.status_code
E        +  and   422 = expected_status({'endpoint': 'applyLeave', 'location': 'body', 'field': 'reason', 'technique': 'BVA', ...})

tests/team/api/test_generated.py:62: AssertionError
=========================== short test summary info ============================
FAILED tests/team/api/test_generated.py::test_generated_case[applyLeave-leave_type_id-BVA-maximum_below-9]
FAILED tests/team/api/test_generated.py::test_generated_case[applyLeave-leave_type_id-BVA-maximum_at-10]
FAILED tests/team/api/test_generated.py::test_generated_case[applyLeave-reason-BVA-minLength_below-32]
```
Effect: the reason boundary values move to lengths 19, 20, 21 and the leave-type boundary moves to 4, 5, 6. Three tests fail:
`leave_type_id maximum_below` and `maximum_at` (the spec now says 4 and 5 are valid but only 3 leave types exist) and
`reason minLength_below` (a 19-character reason is invalid by the new spec but the application still accepts it). That is the
intended effect: the generated tests expose where the application disagrees with the changed specification.

## 17.6 Limits of the generator
Path ids come from fixtures, not the generator. The runner's clamp ceiling for `per_page` (50) is hard-coded, so changing
`per_page.maximum` in the spec produces no failing test. The spec is hand-written and must be kept in step with the code.
Evidence: docs/team/evidence/api/spec-and-generator.png, generated-tests-pass.png, regen-demo.png.