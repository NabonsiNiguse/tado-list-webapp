# Django To‑Do App

A production‑ready task manager with per‑user private lists, authentication, and full CRUD.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install 'Django==5.0.7'  # 5.2.x isn't released as of this writing; pin latest stable 5.x here
django-admin --version
python manage.py migrate
python manage.py createsuperuser  # optional
python manage.py runserver
```

Open http://127.0.0.1:8000 .

### Environment Variables (optional)

- `DJANGO_SECRET_KEY` — set a strong key in production
- `DJANGO_DEBUG` — set to `False` in production
- `DJANGO_ALLOWED_HOSTS` — comma‑separated list of hosts

## Features
- User registration / login / logout
- Private tasks per user
- Create, Read, Update, Delete, Toggle
- Filters: all / completed / incomplete
- Bootstrap 5 UI, Font Awesome icons, responsive
- Flash messages, confirmation dialogs, CSRF protection

## Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

## Tests
```bash
python manage.py test
```

## Production Notes
- Run `python manage.py collectstatic` and serve `/static/` via a proper web server.
- Set `DEBUG=False`, `ALLOWED_HOSTS`, and a strong `SECRET_KEY`.
- Use a real database (PostgreSQL) by editing `DATABASES` in `todo/settings.py`.
- Behind a proxy/SSL, enable the security settings at the bottom of `settings.py`.
"# interactive todolist" 
"# tado-list-webapp" 
