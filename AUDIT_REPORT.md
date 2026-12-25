# Franchise Management System — Audit and Change Report

## Scope

This branch addresses the Student Management blocker first, then fixes related API, authorization, batch, staff, attendance, event, authentication, and reporting issues. It does not modify `main` or the running Render deployment.

## Implemented in this branch

| Area | Change |
|---|---|
| Student registration | Course and batch are optional. Admin and franchise users can register students first, then assign or change course/batch later. |
| Student API | Validates batch/franchise consistency, derives franchise assignment for franchise users, and scopes records to the signed-in user's franchise. |
| Admin Student UI | Adds create, edit, delete, search, course/batch/franchise selectors, fee fields, status, and API error feedback. |
| Franchise Student UI | Removes the requirement to create a batch before admission; supports optional course and batch assignment. |
| Database migration | Adds a nullable, optional `Student.course` foreign key. Existing students remain unassigned to a course until updated. |
| Batch Management | Adds admin create/edit/delete controls; restricts batch changes to admins/franchise heads; validates date ranges and franchise ownership. |
| Batch totals | API returns the count of actual Student records linked to a batch, rather than trusting a manually entered count. |
| Fee validation | API rejects negative totals/paid amounts and prevents fees paid from exceeding total fees. |
| Email/deployment configuration | Adds Gmail SMTP environment settings, `.env.example`, Render deployment guidance, and optional staff credential email tests. |
| Database configuration | Requires PostgreSQL `DATABASE_URL` in production; SQLite is limited to local development. Adds PostgreSQL SSL defaults, connection health checks, and configurable connection age. |
| CI | Adds GitHub Actions for Django checks/tests and frontend production build/lint. |
| Staff Management | Scopes staff lists and detail routes by role/franchise; franchise-side staff registration now supplies login email/password; staff can read only their own staff profile for attendance display. Admins can optionally email staff login email, initial password, role, and franchise from the configured sender. Email failure does not roll back staff creation. |
| Attendance | Restricts listing and writes by role/franchise, validates franchise membership on bulk writes and reassignments, and aligns student status labels with the model (`Leave`, not `WFH`). |
| Franchise Management | Restricts create/update/delete to admins, scopes non-admin listing, fixes delete-by-name handling, removes linked staff login accounts on franchise deletion, and requires an explicit initial password of at least eight characters. |
| Events | Admins can create/update/delete events; franchise UI is read-only. API validates start/end date order. |
| Login and notifications | Login now returns JSON-safe franchise details and updates the shared auth context; notification reads/updates require admin authentication. |
| Reports | Franchise reports use the actual franchise list response and the API-scoped student list. Admin reports display the stored franchise name string correctly. |
| Billing screens | Replaces blank pages with live fee-balance summaries based on student fee totals. |

## Known incomplete areas in the repository

These are not represented as completed features:

- **Payment transactions:** The new billing pages show current `total_fees` and `fees_paid` stored on Student records. There is still no transaction ledger, receipt generation, refund workflow, or online payment collection API.
- **Feedback:** No Feedback model/API exists in this repository. Hard-coded sample feedback has been removed so the page no longer presents invented records.
- **Franchise/staff notifications:** The current Notification model is system-wide and has no per-franchise recipient relation. This branch protects the existing admin notification functions; it does not implement per-franchise or per-staff notification delivery.
- **Certificates:** No certificate-generation backend or workflow exists. The dashboard's inactive “Generate Certificate” button was replaced with a working Students navigation action.
- **Course/batch compatibility:** Batch does not have a Course foreign key in the current schema, so the API cannot verify that a selected batch belongs to a selected course.
- **Student franchise relation:** Student.franchise remains a text field for compatibility with existing data. A normalized foreign-key migration would require a separate data migration and reconciliation of existing franchise names.

## Verification status

- Added seven backend tests covering student admission/assignment/fee validation and optional staff credentials email behavior.
- GitHub Actions run #5 passed: Django system checks and all seven backend tests; frontend production build and ESLint both passed.
- CI uses a test-only SQLite database. It does not verify the live Render PostgreSQL connection or Gmail SMTP credentials.
- The live Render application and production database have **not** been modified or smoke-tested by this branch.

## Deployment notes

- The existing Render startup configuration runs `python manage.py migrate --noinput` before Gunicorn, so the new nullable course migration will be applied during deployment.
- Production must have a real `SECRET_KEY` and PostgreSQL `DATABASE_URL` environment variable. The application now fails closed rather than silently using known development defaults or a local SQLite file.
- Optional staff email requires `EMAIL_HOST_USER=shoratinnovations@gmail.com`, `DEFAULT_FROM_EMAIL=shoratinnovations@gmail.com`, and a Gmail App Password in `EMAIL_HOST_PASSWORD`.
- The standalone `backend/create_superuser.py` script no longer contains a hard-coded email/password; it requires `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` environment variables.

## Review recommendation

Review this branch and run a staging workflow covering admin registration with no course/batch, later assignment, franchise isolation, batch CRUD, staff creation/login, optional SMTP delivery from the Shorat Innovations mailbox, and daily/monthly attendance before merging or deploying.
