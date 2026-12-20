# University Integrated Event Management & Resource Coordination System

Django project with three workflows:

1. Society Member submits an event proposal → the HOD for that department approves/rejects it.
2. After HOD approval, the organizer submits one or more Minute Sheets → E-Wing independently approves/rejects each request.
3. Society Members can request to join approved events; the organizer accepts/rejects team requests.

An approved event remains approved even if an individual Minute Sheet is rejected.

## Requirements

- Python 3.12+
- Django 6.1.3 (as pinned in `requirements.txt`)

## First-time setup (Windows PowerShell)

Open PowerShell in the folder containing `manage.py`:

```powershell
py -m venv env
.\env\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py createsuperuser
py manage.py seed_demo
py manage.py runserver
```

Open `http://127.0.0.1:8000/`. The home page requires login; login and signup are under `/accounts/`.

**This delivery intentionally omits the uploaded virtual environment and SQLite database.** The supplied database contained only accounts and no department/event workflow data. Start with a fresh local database. If an old `db.sqlite3` exists, back it up and remove it before the first migration. Keep the generated migration files after creating them.

## Demo data and first login

After migrations, run:

```powershell
$secure = Read-Host "Local demo password" -AsSecureString
$env:DEMO_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
python manage.py seed_demo
Remove-Item Env:DEMO_PASSWORD
Remove-Variable secure
```

The command is for local development only and refuses to run when `DJANGO_DEBUG=0`. It requires a locally supplied `DEMO_PASSWORD`, applies that password to the demo accounts, and creates the three departments (Electrical Engineering, Information Security, Software Engineering), their HOD accounts/profiles, one E-Wing account/profile, Society Member demo accounts, venues, a pending event proposal, an approved event, and a pending Minute Sheet.

The demo usernames are:

| Role | Username(s) | Dashboard |
|---|---|---|
| Society Member | `member_ee`, `member_is`, `member_se` | `/` |
| HOD | `hod_ee`, `hod_is`, `hod_se` | `/hod/` |
| E-Wing Member | `ewing_demo` | `/resources/ewing/` |
| System Admin | Create separately with `createsuperuser` | `/admin/` |

Running the seed command again resets the demo account passwords to the supplied local `DEMO_PASSWORD`. Never use the command in a deployed system.

For real setup without demo data, create user accounts with the appropriate role in Django Admin, create the matching HOD/E-Wing profile, assign each HOD profile to its Department, and create venues. Public signup is restricted to Society Members and requires a department.

## Roles and URLs

- Society Member: `/` (dashboard), `/my-events/`, `/events/submit/`
- HOD: `/hod/`
- E-Wing member: `/resources/ewing/`
- Admin: `/admin/`
- Login/signup: `/accounts/login/`, `/accounts/signup/`

## Registration switch

Event proposal submission is enabled by default. To close it, set `EVENT_SUBMISSION_OPEN = False` in `config/settings.py`. The view enforces this server-side as well as hiding the action from the workflow; do not rely on hiding a link alone for security.

## Important implementation notes

- The custom user model is `accounts.SocietyMember`; do not change `AUTH_USER_MODEL` after applying migrations.
- HOD and E-Wing accounts are provisioned by the admin. Society Member signup cannot choose privileged roles.
- HODs can review only proposals/change requests belonging to their assigned department.
- E-Wing members can review Minute Sheets, not approve or reject the event itself.
- Venue/time overlaps are checked when proposals are submitted. The check includes pending and approved proposals to avoid two proposals reserving the same space/time.
- Each post-approval change request targets one field and must be approved by the department HOD before it is applied.
- For production deployment, set a private `SECRET_KEY`, `DEBUG = False`, configure `ALLOWED_HOSTS`, HTTPS, and a production database. The bundled settings are for local development only.

## Verification

Run the automated workflow tests with:

```powershell
py manage.py test
```

The tests cover Society Member signup and login, proposal submission, department-scoped HOD review, role-based dashboard access, one-field event change approval, Minute Sheet submission and E-Wing approval/rejection, the invariant that Minute Sheet rejection does not reject the event, venue-overlap prevention, and unauthenticated dashboard protection.


## Interface

The portal uses a shared premium visual system across Society Member, HOD, and E-Wing workspaces: atmospheric indigo/teal backgrounds, a dark branded navigation rail, layered surfaces, responsive metric cards, polished forms/tables, accessible focus states, and compact mobile navigation. The Society Member discovery page includes live client-side filtering over records rendered by Django. Dashboard doughnut charts are generated from live database counts (approved, pending, rejected); empty datasets display a clear empty state. Password fields have a show/hide control. These enhancements do not replace server-side permissions or Django form validation.

Static assets are served from `static/`; the main stylesheet is `static/css/portal.css` and lightweight interactions are in `static/js/portal.js`.

## Verification notes for this source delivery

The automated checks should be run in an environment with the pinned Django dependency installed. In the implementation environment used to prepare this UI update, dependency installation could not reach the package index and Django was not installed, so `manage.py check`, the test suite, migration checks, and browser-level tests could not be executed here. Run the verification commands above after installing requirements.


See [AUDIT_REPORT.md](AUDIT_REPORT.md) for the source audit, remediations, remaining risks, and exact runtime verification commands.

## Campus Connect visual experience

This release includes a refreshed responsive portal interface: a violet/indigo gradient identity, dashboard metric cards, searchable event cards, status visualizations, HOD approval command center, E-Wing resource dashboard, and responsive layouts for smaller screens. Dashboard charts use Chart.js from its public CDN; an internet connection is required for the chart library to load. The Django views, models, forms, URL names, and approval workflows remain in place. Dashboard metric queries are read-only additions for visualization.

## Showcase release notes

- Reworked the global visual system with a coherent indigo, violet, and teal palette, soft ambient background layers, restrained motion, improved typography, and consistent spacing/radii.
- Refined dashboard cards, event cards, status pills, tables, forms, focus states, and responsive navigation.
- Updated dashboard status visualizations to a doughnut chart with real database counts and a no-data state.
- Added the same real-data status visualization to the E-Wing Minute Sheet workspace, including its pending-budget summary.
- Improved event discovery search with a clear no-results state.
- Respects `prefers-reduced-motion`; decorative authentication background motion is disabled when requested.
- No database models or migrations were changed for this UI release.

Chart.js and the optional Google Fonts stylesheet are loaded from public CDNs. An internet connection is required for those external assets; the layout remains usable without the chart library.
