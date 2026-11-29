# 11. Static analysis (SonarQube) and cyclomatic complexity

## 11.1 How we ran it
Tools: SonarQube Community Build v26.11.0.134175 (MQR mode, embedded database, local evaluation setup), sonar-scanner-cli
Docker image, Python 3.12.3, coverage.py.
```bash
docker run -d --name sonarqube -p 9000:9000 sonarqube:community
python scripts/sonar_setup.py http://localhost:9000          # creates the project, quality gate and token
python -m coverage run -m pytest && python -m coverage xml -o coverage.xml
docker run --rm --network host -e SONAR_HOST_URL=http://localhost:9000 -e SONAR_TOKEN=<token> \
  -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli
```
Scope: `sonar.sources=backend/app` (backend application code). Coverage is measured on the business-logic modules
`services.py`, `utils.py` and `api/leaves.py`; other files are excluded from the coverage figure only.
Quality gate (from `sonar_setup.py`): coverage >= 85 %, duplication <= 3 %, no bugs, no vulnerabilities,
reliability and security rating A.

## 11.2 Measured values (local analysis, 2026-11-29)
| Metric | Value | Evidence |
|---|---|---|
| Quality gate | Passed (all conditions passed) | evidence/sonar/sonar-overview.png |
| Lines of code | 955 | sonar-overview.png |
| Cyclomatic complexity | 150 (backend/app) | sonar-complexity.png |
| Cognitive complexity | 126 | sonar-complexity.png |
| Duplicated lines | 0.0 % (0 lines, 0 blocks, 0 files) | sonar-duplications.png |
| Technical debt | 0 min, debt ratio 0.0 % | sonar-maintainability.png |
| Maintainability rating | A | sonar-maintainability.png |
| Reliability | 1 issue, rating C, remediation effort 20 min | sonar-reliability.png |
| Security | 0 issues, rating A, remediation effort 0 | sonar-security.png |
| Security hotspots | 0 (hotspot review rating A) | sonar-hotspots.png |
| Coverage | 100 % (344 lines to cover, 0 uncovered; 122 conditions to cover, 0 uncovered) | sonar-coverage.png |
| Open issues | 1 (python:S8786, see 11.4) | sonar-overview.png, sonar-issues.png |

Cross-check: Sonar's 344 lines and 122 conditions equal the coverage.py totals (344 statements, 122 branches).

## 11.3 What each metric tells us
| Metric | What it tells us | What our value says |
|---|---|---|
| Lines of code | Size of the analysed code without blank lines and comments. | 955 lines. A small codebase, so the other numbers are easy to interpret. |
| Cyclomatic complexity | Number of independent paths through the code, and the minimum number of tests needed to cover them. | 150 paths across 955 lines. The rule function we analysed by hand, validate_leave_window, has 10. |
| Cognitive complexity | How hard the code is to read; nesting is penalised. | 126. Moderate, concentrated in the rule functions. |
| Duplications | Share of lines copied elsewhere. Copies must be fixed in several places. | 0.0 %. A rule change needs to be made in one place only. |
| Technical debt and maintainability | Estimated time to fix maintainability issues, and the rating built on it. | 0 min, debt ratio 0.0 %, rating A. |
| Reliability | Issues that can make the program behave wrongly or become unavailable. | 1 issue (S8786), rating C, 20 min to fix. |
| Security and hotspots | Exploitable weaknesses (security) and code that needs human review (hotspots). | 0 issues, rating A, 0 hotspots. In the CI run the security rating was D because of S4502 (see 11.4). |
| Coverage | Share of lines and branches executed by tests. | 100 % on our business-logic scope. It is not whole-application coverage. |
| Ratings A to E | A summary per quality dimension; the quality gate is built on them. | Reliability C, security A, maintainability A. |

The dashboard shows reliability C because the one open issue, `python:S8786` (regular expression with super-linear
backtracking), is classed as a **reliability** issue in SonarQube's MQR mode. The quality gate still passes because our gate
condition uses the classic `reliability_rating` metric, which is based on **bugs** (0 in our run), not on MQR issues.
This is a mismatch between two views of the same code. We kept the gate as it is and report the issue as an open
finding (see 11.4).
The gate passes although the dashboard shows reliability C because our gate uses the classic `reliability_rating`
metric (based on bugs, which is 0), whereas the MQR dashboard rates the S8786 finding as a reliability issue.

## 11.4 Findings
| Rule | Where | Severity | Decision |
|---|---|---|---|
| python:S4502 (CSRF) | backend/app/__init__.py:11 | Critical (CI run) | Not applicable: the API authenticates with a bearer token in the Authorization header, no cookies are set (source review). Ignored for this one rule and file in sonar-project.properties. Details in 06-ci-quality-gate.md. |
| python:S8786 (regex backtracking) | backend/app/utils.py:11 (EMAIL_RE) | Major | Open. `[^@\s]+\.[^@\s]+` has adjacent parts that both match dots, so crafted input can cause heavy backtracking. Impact is limited because the email field is capped at 255 characters before the regex runs. Residual risk: low. |

## 11.5 Hand-calculated cyclomatic complexity: validate_leave_window (services.py lines 66 to 97)
Handwritten page with the code, the control-flow graph and the calculations: evidence/sonar/cfg.jpg.

Decision points (each if/elif, and each operand of `and`, because it can short-circuit):
| # | Line | Condition | Node |
|---|---|---|---|
| 1 | 70 | end < start | N2 |
| 2 | 72 | start.year != end.year (elif) | N4 |
| 3 | 74 | start < date.today() (elif) | N6 |
| 4 | 78 | not errors | N9 |
| 5 | 80 | days == 0 | N11 |
| 6 | 83 | not errors (first operand of and) | N13 |
| 7 | 83 | overlapping_request(...) (second operand of and) | N14 |
| 8 | 89 | not errors | N17 |
| 9 | 91 | balance.remaining_days < days | N19 |

Formula 1: V(G) = P + 1 = 9 + 1 = 10.
Formula 2 (from the graph): N = 21 nodes, E = 29 edges, so V(G) = E - N + 2 = 29 - 21 + 2 = 10. Both agree.

Independent paths: the formula gives up to 10, but only 7 can occur, because `not errors` is tested three times on the
same variable (N9, N13, N17), which makes some branch combinations contradictory. The 7 feasible paths: valid request,
end before start, two calendar years, past start date, weekend-only range (no working days), overlap, and not enough balance.

## 11.6 Comparison with SonarQube
Sonar reports complexity per file, so we hand-calculated every function in services.py and added them up:
| Function | Lines | V(G) |
|---|---|---|
| ensure_leave_types | 7 to 16 | 3 |
| working_days | 19 to 27 | 3 |
| balance_for | 30 to 44 | 2 |
| balances_for | 47 to 51 | 1 |
| overlapping_request | 54 to 63 | 2 |
| validate_leave_window | 66 to 97 | 10 |
| approve_request | 100 to 119 | 2 |
| Total | | 23 |
