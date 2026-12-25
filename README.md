# Vibe Match

*Discover Your People. Find Your Vibe.*

A verified-student social discovery app. Students prove they belong to a university, then play **Guess Your Vibe**: read anonymous clues about a consenting student, guess, reveal, and like or pass. A mutual like is a match, and matches can chat.

Backend: Django + Django REST Framework. Frontend: React + Vite (`frontend/`).
See `PROJECT_STATUS.md` for what is built and what is planned.

## Run it locally (Windows PowerShell)

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set:

```
SECRET_KEY=<paste output of: python -c "import secrets; print(secrets.token_urlsafe(50))">
DB_ENGINE=sqlite
```

Then:

```powershell
python manage.py migrate
python manage.py seed_university
python manage.py seed_demo_students     # optional: 5 fake students to play with
python manage.py createsuperuser
python manage.py runserver
```

Check `http://127.0.0.1:8000/api/health/`. (The root `/` is a 404 on purpose: there is no homepage, the app is the frontend.)

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** (use `localhost`, not `127.0.0.1`: CORS is configured for it).

### After every `git pull` or new code

```powershell
python manage.py migrate
```

If you skip this you will see `no such column` errors.

## Email confirmation in development

Emails are printed in the terminal where `runserver` is running. After registering, copy the whole link
`http://localhost:5173/confirm-email?token=...` into your browser. Never paste only part of it.

Registration only accepts a university email domain that exists in the `University` table
(`uiu.ac.bd` is seeded; subdomains like `bscse.uiu.ac.bd` work). Add more universities in the Django admin.

Demo accounts (from `seed_demo_students`): `demo1@bscse.uiu.ac.bd` ... `demo5@bscse.uiu.ac.bd`, password `DemoPass-12345!`. Development only.

## Tests

```powershell
python manage.py test
```

## Production notes

- `pip install -r requirements-prod.txt` adds gunicorn, whitenoise and redis support.
- Set `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, database settings and `REDIS_URL` as environment variables. Never commit `.env`.
- Photos and verification documents are stored on local disk (`PRIVATE_MEDIA_ROOT`). Use cloud storage before deploying to a host with an ephemeral filesystem.
- Check before deploying: `python manage.py check --deploy`
