# Production deployment: Vercel and Neon

## Architecture

Vercel hosts this Django project as one Python application. Django serves the server-rendered pages and handles authentication, forms, and database operations. Vercel collects `static/` into its static asset deployment. Neon PostgreSQL is the persistent database. There is no separate frontend service, API origin, or CORS configuration in this project.

## Required Vercel environment variables

Set these for Preview and Production in the Vercel project settings. Keep secrets out of Git and do not use demo credentials in production.

| Variable | Value |
| --- | --- |
| `DJANGO_SECRET_KEY` | A new, private random Django key |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_ALLOWED_HOSTS` | `.vercel.app` plus the production custom hostname, if used |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated `https://` origins for custom domains; Vercel preview host is trusted from `VERCEL_URL` |
| `DATABASE_URL` | Neon pooled PostgreSQL connection string with SSL required |
| `DATABASE_URL_UNPOOLED` | Neon direct connection string, used only by controlled schema migrations |

`RUN_DJANGO_MIGRATIONS=1` opts a single build into a migration. Keep it unset or `0` otherwise. Do not use the unpooled string for normal application requests.

## Setup and first deployment

1. Create or select a Vercel project and link this repository with the repository root as the project root. Vercel detects the Django `manage.py` and WSGI entry point.
2. Create or select a Neon PostgreSQL project and database. Use a new Neon database for a new deployment, or an isolated Neon branch for previews. Do not point previews at production.
3. Add the required environment variables above in Vercel. Add the pooled Neon URL as `DATABASE_URL`. Keep `DJANGO_SECRET_KEY` private and separate by environment.
4. Deploy a preview. Confirm static assets load and inspect application logs. The build does not run migrations automatically.
5. Before the first production migration, verify that Vercel points to the intended Neon project and that its database is empty or separately backed up. Set `RUN_DJANGO_MIGRATIONS=1` for Production only, deploy once, then set it to `0` or remove it. `build.py` uses `DATABASE_URL_UNPOOLED` to migrate and fails if the direct connection is missing. Do not run `seed_demo` in production.
6. Create the initial administrator with Django's `createsuperuser` command against the intended Neon database. Use a private, temporary local environment variable for `DATABASE_URL`; do not paste the connection string into Git or a public issue.
7. Sign in to Django admin and add the real production HOD accounts and departments, the E-Wing reviewer account, and real venues/capacities. Society Member signup requires a department, so signup cannot complete until at least one department exists. The migrated database has no operational records by default.
8. Verify login/signup, role dashboards, proposal submission and HOD review, team requests, event changes, and Minute Sheet submission/review using real authorized accounts and representative records.

## Current deployment notes

- The live production build is deployed from local source files because Vercel could not access the configured GitHub repository. Automatic deployments require connecting Vercel to the correct repository with GitHub authorization.
- The production Neon database contains the Django schema only. The local SQLite demo records were not imported.
- Vercel project SSO protection was disabled after approval, so visitors can reach the Django login page.

## Existing SQLite data

The local `db.sqlite3` is not deleted or modified by the deployment settings. The deployment never imports it. If its records need to be preserved in Neon, first make a separate backup, inspect and export the intended records, migrate the target schema, and import into a new or verified empty Neon database. Compare row counts and logins before directing production traffic. Do not restore into an existing production database without an explicit backup and a reviewed import plan.

## Local validation

```powershell
py -m pip install -r requirements.txt
py manage.py check
py manage.py test
py manage.py makemigrations --check --dry-run
py manage.py collectstatic --noinput
```

The app requires no CORS allowlist because the Django-rendered UI and its form requests share the same origin. The only current external browser assets are Google Fonts and Chart.js from public CDNs.
