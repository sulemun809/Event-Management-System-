# Independent QA Review — University Event Management System

## Scope and method

Reviewed the full delivered project tree, not only the previously changed files: Django settings, URLconfs, models, forms, views, migrations, management command, all templates, CSS, JavaScript, README, and automated tests. Compared the audited tree with the original project archive. Ran Python bytecode compilation, static URL-name/reference checks, POST-form CSRF-token checks, and CSS parsing. Attempted to install the pinned Django dependency to execute runtime checks; the package index was unreachable. Playwright was installed, but no Chromium browser binary was available.

## Issues found

1. **Private proposal visibility:** `event_detail` previously allowed any Society Member in the same department to view another organizer's pending or rejected proposal. Department membership is not sufficient authorization to view non-public proposals.
2. **Team decision input:** invalid `decision` values were silently ignored and redirected, giving no validation feedback.
3. **Concurrent review handling:** team request and event/change review actions did not consistently re-fetch pending records under a transaction before applying a decision, allowing stale concurrent requests to race.
4. **Event approval conflict recheck:** HOD approval did not re-check venue overlap at decision time, even though proposals were checked at submission time. A later proposal/change could otherwise make the reservation conflict before approval.
5. **Verification gap:** the existing suite was focused on one end-to-end workflow and a handful of access cases; the `events/tests.py` module had no meaningful tests before this pass.
6. **Environment limitations:** Django runtime checks, migrations, server-rendered template checks, and browser-level tests could not be executed in this environment.

## Fixes applied in this pass

- Restricted non-approved event detail pages to the event organizer; approved events remain discoverable to Society Members.
- Added explicit validation feedback for invalid team decisions.
- Wrapped team decisions in atomic transactions and re-fetched pending requests with `select_for_update()` before changing status.
- Re-fetched pending events inside an atomic transaction for HOD decisions and re-checked venue conflicts before approval.
- Reworked change-request review so the pending change and target event are locked and revalidated in one transaction; failed validation leaves the request pending and does not save the event change.
- Added regression tests for private proposal visibility, organizer access to their own pending proposal, and invalid team decision handling.

## Follow-up verification from the developer laptop (2026-12-14)

The developer executed the project in its Windows virtual environment and supplied these actual results:

- `py manage.py check`: PASS — “System check identified no issues (0 silenced).”
- `py manage.py makemigrations --check --dry-run`: PASS — “No changes detected.”
- `py manage.py test`: 13 tests discovered; 12 passed and 1 failed. The failing case was `accounts.tests.ApprovalWorkflowTests.test_login_authenticates_registered_society_member`. The failure was in the test assertion, not evidence of failed authentication: login redirects to the role-aware `dashboard` router, which intentionally issues a second redirect for Society Members to `home`. `assertRedirects()` followed only the first target and expected it to render 200, but the router correctly returned another 302.

The test was corrected to assert the first redirect without fetching it, verify the authenticated session user ID, then separately verify that the dashboard router redirects Society Members to the home page and that the home page returns 200. This correction has not yet been executed in a Django test run; the next run must confirm it.

## Checks performed and results

| Check | Result | Notes |
|---|---|---|
| Python `compileall` | PASS | All Python modules compile. |
| Template `{% url %}` reference scan | PASS | 18 declared names; no unresolved template references found. |
| POST form CSRF scan | PASS | All detected POST forms include `{% csrf_token %}`. |
| CSS parse | PASS | `tinycss2` parsed 85 top-level rules with zero parse errors. |
| Django `manage.py check` | PASS (developer laptop) | System check reported no issues. |
| Django `manage.py test` | FAIL (developer laptop, before test correction) | 12 passed, 1 failed due to the redirect assertion described above. Corrected test is not yet rerun. |
| `makemigrations --check --dry-run` | PASS (developer laptop) | No changes detected. |
| Browser / responsive / console QA | NOT RUN | Playwright package exists, but Chromium executable is not installed; no browser run was possible. |
| Live server / database workflows | NOT RUN | Requires Django runtime. |

## Tests added

- Same-department Society Member cannot view another organizer's pending proposal (404).
- Organizer can view their own pending proposal (200).
- Invalid team-management decision leaves the request pending and redirects with feedback.

Existing tests were retained; none were deleted or weakened.

## Known risks and unverified areas

- **Do not interpret this as a zero-bug certification.** Django tests, migration checks, and browser tests have not run.
- SQLite does not provide effective row-level `SELECT FOR UPDATE` locking. The transaction/locking changes improve behavior on databases that support row locks, but SQLite cannot guarantee equivalent concurrency safety. Venue-overlap prevention also remains vulnerable to concurrent booking races without a database-level reservation constraint/serialization strategy.
- Event approval conflict checking and change-request conflict checking are application-level checks; concurrent independent transactions may still race on SQLite.
- No actual browser inspection was possible, so responsive overflow, keyboard behavior, focus order, screen-reader output, and JavaScript console errors remain unverified.
- The current project still uses separate role templates rather than one fully shared dashboard shell. This is maintainability debt, not a demonstrated runtime failure.
- Production deployment requires a real secret key, `DEBUG=False`, explicit allowed hosts, HTTPS/security settings, backup policy, and production-grade database configuration.
- The current search interaction filters only event cards already rendered in the page; it is not server-side search or pagination.

## Commands required on the developer laptop

Run from the project root in PowerShell:

```powershell
py -m venv env
.\env\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py manage.py check
py manage.py test
py manage.py makemigrations --check --dry-run
```

Then manually exercise signup/login/logout, member proposal submission, HOD approve/reject, team request accept/reject, change request approve/reject, and Minute Sheet submit/approve/reject. Use a backup of any existing SQLite database before running seed commands.
