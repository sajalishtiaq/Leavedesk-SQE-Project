# 14. Test completion report

## 14.1 What was tested
| Area | Result | Evidence |
|---|---|---|
| Unit / white-box | 344 statements and 122 branches, 100 % on the business-logic modules; MCC and MC/DC on the review, cancel and overlap decisions | 12-white-box-mcc-mcdc.md |
| API / integration | 236 tests: EP and 3-point BVA on all inputs (71 generated cases), rejections, invalid transitions, repeated requests, read-back after success and rejection | 16-api-testing.md |
| Test-data generation | OpenAPI spec, generator, regeneration after two constraint changes | 17-test-data-generation.md |
| Mutation | mutmut 98.9% (4 equivalent mutants), custom operators 95.7% (2 equivalent) | 10-mutation-testing.md |
| Static analysis | SonarQube quality gate passed; 0 bugs, 0 duplication, 1 open smell (S8786), CSRF rule S4502 judged not applicable | 11-static-analysis.md |
| Browser E2E | 4 use cases, 12 flows | 03-use-cases.md, Playwright report |
| Usability / accessibility | axe and Lighthouse before and after one screen fix | 08-usability-accessibility.md |
| Security | access matrix 9/9, ZAP passive scan, dependency audit | 07-security-assessment.md |
| Performance and recovery | p95 and failures at 1 and 5 users, 2 runs each; 3 recovery tests | 05-performance-plan.md |
| CI | all checks required on main; one fix PR (red then green) and one blocked PR | 06-ci-quality-gate.md |

## 14.2 Not tested and deviations
Not tested: two different pending requests approved at the same moment (a race on `used_days`), only the balance-row race was
reproduced (DEF-009); other browsers, mobile, large data volumes, MySQL, active security scanning. Deviations: unit and API tests
freeze the date to 2027-03-10 and use cheap password hashing; E2E tests run serially on one SQLite database.

## 14.3 Open defects
Open: DEF-002, 003, 004, 005, 006, 007, 008, 009, 010. Closed: DEF-001. Open Major: DEF-003, DEF-004, DEF-009.

## 14.4 Residual risk per risk
| Risk | Score | What the testing showed | Residual |
|---|---|---|---|
| PR1 balance integrity | 15 | 100 % statement and branch coverage, MCC and MC/DC on the review and cancel decisions, mutation score 100%, recovery tests pass; DEF-009 (balance-row race) open and concurrent approvals not tested | High until DEF-009 is fixed |
| PR6 authentication configuration | 15 | DEF-003, DEF-004, DEF-006 open; token in localStorage; no security headers | High |
| PR2 authorization | 10 | access matrix 9/9, decision tables pass | Low |
| PR3 date and working-day rules | 12 | EP, BVA and mutation clean; DEF-005 boundary inconsistency (minor) | Low |
| PR4 state machine | 12 | 4 allowed and 8 disallowed transitions pass | Low |
| PR5 input validation | 12 | DEF-001 fixed through PR#5; DEF-002 open (minor) | Low |
| PR7 persistence | 8 | 3 recovery tests pass | Low |
| PR8 accessibility | 9 | axe and Lighthouse before and after: 3 and 3 | Low |
| PR9 performance | 6 | p95 within the limit at 1 and 5 users; failures: 2 | Medium until DEF-009 is fixed |
| PJ1 schedule and tool familiarity | 12 | scripts automate setup; weekly reports | Medium |
| PJ2 heavy tools on laptops | 9 | SonarQube, ZAP, k6, Playwright all ran | Low |
| PJ3 upstream disappears | 3 | fork and baseline tag | Low |

## 14.5 Release criteria, actual against target
| Criterion | Target | Actual | Met |
|---|---|---|---|
| EC1 balance integrity | 100 % coverage; mutation >= 95 %; no killable custom mutant | 100 %; 95.7; 2 | yes |
| EC2 authentication configuration | no hard-coded secret, debug off, no High or Critical dependency finding | DEF-003 and DEF-004 open; dependency audit | No |
| EC4 no open Major defect in the two workflows | 0 | 1 (DEF-009; DEF-003 and DEF-004 are security Major) | No |

## 14.6 Decision
**HOLD.** Two of the three release criteria are not met. Fix DEF-003, DEF-004 and DEF-009 through the pipeline (the DEF-009 patch is in
`docs/team/fix-pr/`), then re-run the performance and security checks and reassess.