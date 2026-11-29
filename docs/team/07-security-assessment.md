# 07. Defensive security assessment (local copy, synthetic data, test accounts only)

## 7.1 Attack surface
| Route | Method | Data | Access |
|---|---|---|---|
| /api/auth/login, /api/auth/register | POST | email, password | public |
| /api/leave-requests | POST, GET | leave type, dates, reason; filters | any signed-in user (employees see only their own) |
| /api/leave-requests/{id} | GET | one request | owner or admin; others get 404 |
| /api/leave-requests/{id}/review | POST | decision, note | admin only, not own request, pending only |
| /api/leave-requests/{id}/cancel | POST | none | owner only |
| /api/leave-balances | GET | user_id, year | own balances; any user's only for admin |
| /api/team | GET | all employees | admin only |
Data involved: users (password hashes), leave requests, leave balances. Authentication is a JWT (HS256) sent as
`Authorization: Bearer` and stored by the web app in `localStorage`; no session cookies are used.

## 7.2 Access matrix and automated verification
Verified with `e2e/tests/access.spec.ts` (Playwright, real API and UI), results in `docs/team/evidence/access_matrix_results.json`.
| # | Role | Action | Expected | Observed | Evidence |
|---|---|---|---|---|---|
| 1 | employee (other) | review someone else's request | 403 | 403 | POST /leave-requests/{id}/review |
| 2 | employee (owner) | approve own request | 403 | 403 | POST /leave-requests/{id}/review |
| 3 | employee (other) | view someone else's request | 404 | 404 | GET /leave-requests/{id} |
| 4 | employee (other) | read someone else's balances | 403 | 403 | GET /leave-balances?user_id= |
| 5 | anonymous | list requests | 401 | 401 | GET /leave-requests |
| 6 | admin | cancel an employee's request | 403 | 403 | POST /leave-requests/{id}/cancel |
| 7 | employee (owner) | view own request | 200 | 200 | GET /leave-requests/{id} |
| 8 | admin | approve an employee's request | 200 | 200 | POST /leave-requests/{id}/review |
| 9 | employee (UI) | open the approvals screen | redirected | redirected | browser URL |
Allowed actions: 7, 8. Denied actions: 1 to 6 and 9. The API-level decision tables (`test_review_decision_table`,
`test_cancel_decision_table`, `test_balances_user_id_permissions`, `test_admin_required_decorator_on_team_endpoint`) cover the same rules.
Screenshots: evidence/security/access-matrix-run.png, access-matrix-json.png.

## 7.3 OWASP ZAP passive scan
`scripts/zap_passive.sh` starts ZAP in Docker with the attack-on-start option off and runs the Playwright tests for both workflows
and the access checks through the ZAP proxy. Passive mode only reads the traffic; no attack is sent.
Alerts found (from `zap_alerts.json`):

Controls reviewed, corroborated with the source:
| Control | Observation | Source evidence |
|---|---|---|
| Token handling | No cookies; the JWT is stored in `localStorage`, so cookie flags (HttpOnly, Secure, SameSite) do not apply and an XSS bug would expose the token. Lifetime 12 h, no revocation. | grep `localStorage` in `frontend/src`; `JWT_ACCESS_TOKEN_EXPIRES` in `config.py` |
| Role checks | Enforced on the server per endpoint, not only hidden in the UI. | `leaves.py` lines 224, 241, 243 and 198; `utils.admin_required` |
| Security headers | None set (no CSP, X-Frame-Options, X-Content-Type-Options), which is what the ZAP header alerts report. | no `after_request` hook in `app/__init__.py`; `curl -I` output |
| CORS | Limited to the configured origin (default http://localhost:5173). | `config.py` `CORS_ORIGINS` |
| Debug mode | The documented start command runs with `debug=True`. | `backend/run.py` |
Screenshots: zap-summary.png, zap-report.png, controls-source.png.

## 7.4 Dependency audit
| Tool | Scope | Result |
|---|---|---|
| pip-audit | backend/requirements.txt resolved packages: Flask 3.1.3, Flask-Cors 6.0.5, Flask-JWT-Extended 4.7.4, Flask-SQLAlchemy 3.1.1, PyJWT 2.15.1, PyMySQL 1.2.4, python-dotenv 1.2.4, SQLAlchemy 2.1.9, Werkzeug 3.1.9 and their dependencies | None |
| npm audit | frontend/package-lock.json | 2 moderate vulnerabilities |
Evidence: evidence/security/pip_audit.json, npm_audit.json, pip-audit.png, npm-audit.png.

## 7.5 Findings
| ID | Component | Evidence | Likely impact | Recommended correction | Severity | Risk |
|---|---|---|---|---|---|---|
| SEC-1 (DEF-003) | `app/config.py` lines 12 to 21 | SECRET_KEY and JWT_SECRET_KEY fall back to a constant in the source | anyone can forge an admin token | fail at startup if the key is missing outside test mode | High | PR6 |
| SEC-2 (DEF-004) | `backend/run.py` | `debug=True` in the documented start command | interactive debugger and reloader if reachable | read FLASK_DEBUG from the environment, never hard-code it | High | PR6 |
| SEC-3 (DEF-006) | /api/auth/login | 10 wrong passwords in a row all return 401, never blocked | online password guessing | rate limit per IP and account | Medium | PR6 |
| SEC-4 | web app token storage | JWT in localStorage, 12 h, no revocation | token theft by XSS stays valid 12 h | httpOnly SameSite cookie, or shorter expiry with refresh | Medium | PR6 |
| SEC-5 | HTTP responses | no CSP, X-Frame-Options, nosniff (ZAP and curl -I) | clickjacking, MIME sniffing | add the headers (for example Flask-Talisman) | Low | PR6 |
| SEC-6 (DEF-008) | react-router-dom | npm audit, 2 moderate advisories | open redirect if a link target comes from user input (not reachable here) | upgrade to a fixed version | Medium | PR6 |

## 7.6 Verified controls (no finding)
Every state-changing endpoint needs a valid token (401 otherwise). Registration always creates role employee. An employee reading
another employee's request gets 404 and another's balances 403. All database access goes through the ORM with bound parameters.
Passwords are stored hashed, and inactive users are rejected on every request.