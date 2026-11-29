# 10. Mutation testing

## 10.1 Tool and scope
mutmut 3.8.1 on `app/services.py`, `app/utils.py` and `app/api/leaves.py`, the files that hold the business
rules, run with `scripts/run_mutation.sh` in an isolated copy (`/tmp/mutation_ws`) so the repository is never modified.
Score = killed / (killed + survived). 

## 10.2 Results
| Run | Tests | Mutants | Killed | Survived | Score |
|---|---|---|---|---|---|
| A | without the killer tests | 350 | 284 | 66 | 81.1% |
| B | with the killer tests and our own tests | 350 | 346 | 4 | 98.9% |
Evidence: `docs/team/evidence/mutation/` (summaries, result lists, survivor diffs) and screenshots.

## 10.3 Analysis of the surviving mutants

| #  | Mutant                                      | Change                                       | Class          | Why it survived                                                           | Killed by                                                  |
| -- | ------------------------------------------- | -------------------------------------------- | -------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------- |
| 1  | `services.x_balance_for__mutmut_5`          | user filter removed                          | missing test   | no test had two users' balances                                           | `test_balance_for_filters_by_user_type_and_year`           |
| 2  | `…_balance_for__mutmut_6`                   | leave-type filter removed                    | missing test   | same                                                                      | same                                                       |
| 3  | `…_balance_for__mutmut_7`                   | year filter removed                          | missing test   | same                                                                      | same                                                       |
| 4  | `…_balance_for__mutmut_14`                  | `used_days=None`                             | equivalent     | the ORM skips `None` and the column default 0 applies (check `models.py`) | not killable                                               |
| 5  | `…_balance_for__mutmut_19`                  | `used_days=0` removed                        | equivalent     | column default is 0                                                       | not killable                                               |
| 6  | `…_balances_for__mutmut_7`                  | `order_by(None)`                             | missing test   | ordering never asserted                                                   | `test_balances_for_follows_sort_order_not_insertion_order` |
| 7  | `…_overlapping_request__mutmut_20`          | `filter(None)` instead of `id != exclude_id` | missing test   | exclude_id tested with one request only                                   | `test_overlap_exclude_id_only_excludes_that_request`       |
| 8  | `…_validate_leave_window__mutmut_3`         | end-date message set to `None`               | weak assertion | tests checked 422 only                                                    | `test_validate_messages_exact`                             |
| 9  | `…_validate_leave_window__mutmut_6`         | message gets `XX` prefix                     | weak assertion | same                                                                      | same                                                       |
| 10 | `…_validate_leave_window__mutmut_17`        | past-date message `None`                     | weak assertion | same                                                                      | same                                                       |
| 11 | `…_validate_leave_window__mutmut_36`        | no-working-days message changed              | weak assertion | same                                                                      | same                                                       |
| 12 | `…_validate_leave_window__mutmut_50`        | overlap message changed                      | weak assertion | same                                                                      | same                                                       |
| 13 | `utils.Validator.text__mutmut_2`            | default `max_length` 500 to 501              | missing test   | default never exercised                                                   | `test_text_default_max_length_is_500`                      |
| 14 | `utils.Validator.integer__mutmut_2`         | default `minimum` 0 to 1                     | missing test   | default never exercised                                                   | `test_integer_default_minimum_is_zero`                     |
| 15 | `utils.Validator.raise_if_errors__mutmut_1` | message `None`                               | weak assertion | message never asserted                                                    | `test_raise_if_errors_message`                             |
| 16 | `utils.x_json_body__mutmut_8`               | status argument 400 removed                  | equivalent     | `ApiError` default status is 400 (`utils.py` line 15)                     | not killable                                               |
| 17 | `utils.x_pagination_args__mutmut_22`        | same                                         | equivalent     | same                                                                      | not killable                                               |
| 18 | `api.leaves.x_get_request_or_404__mutmut_7` | message `None`                               | weak assertion | message never asserted                                                    | `test_not_found_messages`                                  |
| 19 | `utils.x_current_user__mutmut_15`           | message changed                              | weak assertion | message never asserted                                                    | `test_current_user_message`                                |
Totals for our analysis: missing test 7, weak assertion 8, equivalent 4.

## 10.4 What we did about them
Weak assertions: tests now assert every error message exactly. Missing tests: tests were added for the balance lookup filters,
the balance ordering, `exclude_id` in the overlap check and the validator defaults. We also wrote 3 killer tests ourselves
(`tests/team/unit/test_my_killers.py`) and confirmed by hand that each fails when its mutant is applied.
The 4 equivalent mutants cannot be killed: they change nothing observable (`ApiError` defaults to status 400, and the model column
defaults `used_days` to 0), so the maximum score is 98.9%.

## 10.5 Custom mutation operators
| Operator | Rule it attacks                           | What it changes                                                |
| -------- | ----------------------------------------- | -------------------------------------------------------------- |
| ROLE     | admin-only review (BR2)                   | negates `is_admin`                                             |
| STATUS   | state changes (BR3)                       | swaps a status word for the next one                           |
| OWNER    | ownership in review and cancel (BR2, BR4) | flips `==` and `!=` on `user_id`                               |
| LIMIT    | input limits (BR1)                        | plus or minus 1 on reason, note, `per_page` and weekday limits |
| BALANCE  | balance boundary (BR1)                    | `<` to `<=` and `>` on `remaining_days`                        |
| USED     | shared record                             | flips the sign of `used_days` updates                          |

 They are based on our business rules (BR1 to BR4 and the shared record). Each mutant is
applied to a copy of the code, the whole suite is run, and the mutant counts as killed if any test fails.
| Run | Mutants | Killed | Survived | Score |
|---|---|---|---|---|
| A (without `test_filters_strict.py`) | 46 | 40 | 6 | 87% |
| B | 46 |  44 | 2 | 95.7 % |
Run A survivors were real test gaps in the list filters (OWNER, STATUS). Run B's 2 survivors are equivalent: the `decision` length
limit (`max_length=20`) is redundant because any value other than approve or reject is rejected anyway.

## 10.6 Quality gate thresholds
mutmut score >= 95 %; no killable custom mutant. 