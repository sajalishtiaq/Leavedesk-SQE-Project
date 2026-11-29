# 15. Weekly progress reports

## Report 1, period ending 2026-11-29
| Item | Plan | Actual | Variance / control action |
|---|---|---|---|
| Requirements covered | 12/12 | 12/12 | none |
| Tests automated (unit / API / E2E) | all phases | 330 pytest (API 236) / E2E [n] | on plan |
| Coverage / mutation score | 100 % / >= 95 % | 100 % / [mutation score] | met |
| Defects opened / closed / reopened | | 10 / 0 / 0 | reopen rate 0 / 0 = n/a |
| Defect density | defects per KLOC (0.955 KLOC analysed by Sonar) | 10 / 0.955 = 10.5 per KLOC | DEF-001, 003, 004, 009 are Major |
| Effort (h) vs estimate | see 02-test-plan 2.7 | 30 | I don't know😭 |
Control actions: mutation job failed with exit 126 (script not executable in git), fixed with `git update-index --chmod=+x`; SonarQube
gate failed on a CSRF rule (S4502), investigated and scoped after checking the source; WSL line-ending and Windows-npm problems fixed
by switching to the Linux Node; demos next week, so areas were worked in parallel.
GQM reading: 100 % requirements coverage does not mean no defects; DEF-009 appeared only under concurrent load, and the security
defects only through source review.

## Report 2 (final), period ending [final date]
| Item | Plan | Actual | Variance / control action |
|---|---|---|---|
| Requirements covered | 12/12 | 12/12 | none |
| Defects opened / closed / reopened | | 10 / 1 / 0 | reopen rate 0 / 1 = 0 % |
| Defect density | | 10 / 0.955 = 10.5 per KLOC | 9 still open |
| Effort (h) vs estimate | 83.8 | [total hours] | [explain the largest variance] |
Control actions: fix PR for DEF-001 merged, blocked PR kept open as evidence, performance run found the DEF-009 race, release decision HOLD.