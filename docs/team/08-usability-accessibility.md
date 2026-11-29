# 08. Usability and Accessibility

## 8.1 Automated tasks (Playwright)
* Workflow A task: `UC1-E1` / `UC1-E2` open the form, submit a value the rule rejects, assert that the message tells the user what to fix, correct it, assert the confirmation "Request sent...".
* Workflow B task: `UC2-E1` (reject without note -> message -> correct -> success).
* Keyboard test `KB-1` (`e2e/tests/a11y.spec.ts`): focus order Leave type -> Start date -> End date -> Reason -> Send request, then Enter submits the form.

## 8.2 Tools and procedure
1. `cd e2e && npm run a11y:before` -> axe-core (WCAG 2.0/2.1 A + AA + best-practice) on login, apply form, my leave, approvals; JSON in `evidence/a11y/axe_before_*.json`.
2. `LABEL=before npm run lighthouse` -> Lighthouse accessibility, best practices, SEO on the logged-in screens; JSON in `evidence/lighthouse/`.
3. Merge duplicates: an issue found by both tools counts once (same element + same underlying problem). Fill the table below from the JSON.
4. Fix ONE screen (see 8.4), run `npm run a11y:after` and `LABEL=after npm run lighthouse`, compare.

## 8.3 Findings (axe-core and Lighthouse, de-duplicated)
Both tools were run on the key screen of every use case: login (UC-4), apply form (UC-1), my leave (UC-3) and approvals (UC-2).
Lighthouse's accessibility audits are axe-core rules, so an issue found by both is counted once (same screen, same rule, same element).
Result: 5  axe nodes + n/a Lighthouse nodes = n/a unique issues. Prioritised by axe impact (critical > serious > moderate > minor)
x number of users affected (login and the apply form are used by everybody).


**Found by source review and the keyboard test only (neither tool can detect these):**
| Element | Problem | User impact | Fix |
|---|---|---|---|
| Apply form field errors (`ApplyLeaveModal.jsx`) | Error text is not linked to its field (`aria-describedby`, `aria-invalid` missing) | Screen reader users are not told which field to correct | Link each error to its field |
| `InlineAlert.jsx` | Errors use `role="status"` | Error messages are not announced assertively | `role="alert"` for the error tone |
| `Modal.jsx` | No focus on open, no Tab trap, no focus return | Keyboard users start outside the dialog and can tab behind it | Focus first field, trap Tab, restore focus |

## 8.4 Before / after
Fixed screen: **apply-leave form (UC-1)**. Same build, machine and reset database for both runs.
| Screen | axe serious+critical before | after | axe total before | after | LH accessibility before | after | LH best-practices before | after | LH SEO before | after |
|---|---|---|---|---|---|---|---|---|---|---|
| login | 3 | 2 | 3 | 2 | 100 | 100 | 100 | 100 | 91 | 91 |
| apply_leave | 5 | 0 | 6 | 1 | n/a | n/a | n/a | n/a | n/a | n/a |
| my_leave | 4 | 0 | 5 | 1 | 100 | 100 | 100 | 100 | 91 | 91 |
| approvals | 11 | 0 | 12 | 1 | n/a | n/a | n/a | n/a | n/a | n/a |

| Check | Before | After |
|---|---|---|
| axe serious + critical, apply_leave | 3 | 2 |
| Lighthouse accessibility, apply_leave | 5 | 0 |
| KB-2 (focus into dialog, errors linked and announced, focus returns) | FAIL (`evidence/a11y/kb2_before.txt`) | PASS (`evidence/a11y/kb_after.txt`) |

## 8.5 What was changed
- `Modal.jsx`: focus moves into the dialog, Tab is trapped, focus returns to the opener on close.
- `InlineAlert.jsx`: `role="alert"` for errors. `ApplyLeaveModal.jsx`: `aria-invalid`, `aria-describedby` and `role="alert"` on field errors.
Evidence: `docs/team/evidence/a11y/` (axe JSON before and after, logs), `docs/team/evidence/lighthouse/` (JSON and HTML before and after).
Limits: tools find roughly a third of accessibility problems; the ARIA and focus changes are verified by KB-2, not by the scores. Not tested: screen readers, zoom, mobile.