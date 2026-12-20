"""Optional one-time Django migration during a Vercel build.

Set RUN_DJANGO_MIGRATIONS=1 only for the first deployment to a new database.
The app uses DATABASE_URL (pooled) at runtime; migrations use the direct URL.
"""

import os


def main():
    if os.environ.get("RUN_DJANGO_MIGRATIONS") != "1":
        return

    direct_url = os.environ.get("DATABASE_URL_UNPOOLED", "").strip()
    if not direct_url:
        raise RuntimeError("DATABASE_URL_UNPOOLED is required for deployment migrations.")

    os.environ["DATABASE_URL"] = direct_url
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    import django
    from django.core.management import call_command

    django.setup()
    call_command("migrate", interactive=False, verbosity=1)


if __name__ == "__main__":
    main()
