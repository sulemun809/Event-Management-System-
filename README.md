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
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. The home page requires login; login and signup are under `/accounts/`.

**This delivery intentionally omits the uploaded virtual environment and SQLite database.** The supplied database contained only accounts and no department/event workflow data. Start with a fresh local database. If an old `db.sqlite3` exists, back it up and remove it before the first migration. Keep the generated migration files after creating them.

## Demo data and first login

After migrations, run:

```powershell
python manage.py seed_demo
```

The command is safe to run more than once. It creates the three departments (Electrical Engineering, Information Security, Software Engineering), their HOD accounts/profiles, one E-Wing account/profile, Society Member demo accounts, venues, a pending event proposal, an approved event, and a pending Minute Sheet.

For newly created demo accounts, the password is `DemoPass123!`:

| Role | Username(s) | Dashboard |
|---|---|---|
| Society Member | `member_ee`, `member_is`, `member_se` | `/` |
| HOD | `hod_ee`, `hod_is`, `hod_se` | `/hod/` |
| E-Wing Member | `ewing_demo` | `/resources/ewing/` |
| System Admin | Create separately with `createsuperuser` | `/admin/` |

If you run the seed command after changing a demo account's password, it does not reset that password. These demo credentials are for local development only; do not use them in a deployed system.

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
python manage.py test
```

The tests cover Society Member signup, proposal submission, department-scoped HOD review, one-field event change approval, Minute Sheet submission and E-Wing approval, venue-overlap prevention, and unauthenticated dashboard protection.
