# Shorat Innovations Franchise Management System

## Local development

1. Copy `backend/.env.example` to `backend/.env` and set a local Django secret. SQLite is used while `DJANGO_DEBUG=True` and `DATABASE_URL` is empty.
2. Install backend dependencies from `backend/requirements.txt`, then run `python manage.py migrate` and `python manage.py runserver` from `backend/`.
3. Set the public `VITE_API_URL=http://127.0.0.1:8000` value in the root `.env` and run `npm ci` and `npm run dev` from `frontend/shorat-connect/`.
4. For local credential-email testing, set `EMAIL_HOST_PASSWORD` only in the backend `.env` to a Google App Password. CI uses Django's in-memory backend and never sends real email.

## Operational documentation

- [Audit and repair report](AUDIT_REPORT.md)
- [Staff email diagnosis and staging verification](EMAIL_DELIVERY_DIAGNOSIS.md)
- [Hostinger VPS deployment](DEPLOYMENT_HOSTINGER.md)
- [Environment variables](DEPLOYMENT_ENV.md)

Staff credential emails are optional. Staff can be created without a franchise and duplicate contact names/emails are allowed. A login email must remain unique; a repeated contact email does not create a second login account.

The current billing pages summarize student fee balances; they do not provide a transaction ledger or online payment processing. Feedback and certificate-generation workflows also need backend implementation before they can be treated as production features.
