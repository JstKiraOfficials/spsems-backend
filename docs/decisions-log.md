# Decisions Log

<!-- Purpose: single source of truth for all architectural decisions, design
     corrections, and open business/policy questions for spsems-backend.
     Add new rows to the relevant section; never delete existing rows.
     Resolved open questions are moved to the decisions table with a date
     and reference. -->

This log records every agreed architectural decision and design correction made during the design and build of `spsems-backend`. Open questions are listed separately at the bottom with blank owners until resolved.

---

## Architectural Decisions

| # | Date | Decision | Decided by | Reference |
|---|------|----------|------------|-----------|
| 1 | — | Backend-only repository (`spsems-backend`). The Next.js web client, Flutter mobile client, ML service, and design system live in separate repositories. Folder `README.md` files document the endpoints and screens each folder owns. The API contract is committed as `docs/api/openapi.yaml` and treated as the source of truth for client type generation. | — | 5.1, 5.5 |
| 2 | — | Three-level tenancy model: Institution → Faculty → Department. The faculty label is configurable per institution (`Faculty`, `School`, `College`). A hidden default faculty is created automatically when an institution does not use a faculty tier, so every department always has a parent. | — | 3.1, 4.4 |
| 3 | — | Role model split: `Institution Admin` is the tenant super-admin; `Dean` has faculty-level read-only oversight; `HOD` holds department-level final grade sign-off authority. Multi-role support is implemented via a scoped `RoleAssignment` model that ties a user to a role within a specific scope (institution, faculty, or department). | — | 3.2 |
| 4 | — | Sign-in identity: students authenticate with matric number + password; staff authenticate with staff ID + password. A verified email address is accepted as an alternative identity for both. Platform Admins sign in by email on a separate admin path. The institution is resolved from the subdomain on the web client and from an institution code on the mobile client. | — | 6.5, 8.1 |
| 5 | — | Hybrid account activation: every imported or invited account receives an activation code; if an email address is present an activation link is also sent. Using either method cancels the other. On first sign-in users are prompted to add or verify their email; students may skip this step, Institution Admins may not. | — | 8.1 |
| 6 | — | Password reset: users with a verified email can request a self-service reset link (valid 30 minutes). Users without a verified email receive an admin-issued 24-hour reset code. The issuing authority depends on the user's role: Coordinator or HOD for students; Institution Admin for staff; Platform Admin for Institution Admins. | — | 8.1 |
| 7 | — | Template-based matric and staff ID formats using tokens: `{YY}`, `{YYYY}`, `{FAC}`, `{DEPT}`, `{N:n}`, `{A:n}`, `{X:n}`, plus arbitrary literals. Each institution has a default format; departments may override it. Formats are versioned by effective-from admission year. Format configuration is optional until institution activation. | — | 6.5 |
| 8 | — | TOTP MFA is mandatory for Platform Admin, Institution Admin, and HOD roles. Each user stores 10 single-use recovery codes, hashed, in a custom recovery-code table (not Django's built-in). | — | 8.1 |
| 9 | — | Phase-based delivery across Phases 00–77. Each phase produces exactly one commit, one branch, and one pull request. No phase may merge work belonging to a later phase. | — | 14 |

---

## Design Corrections

| # | Date | Correction | Decided by | Reference |
|---|------|------------|------------|-----------|
| 10 | — | `core` references the institution and department models by the settings strings `SPSEMS_INSTITUTION_MODEL` and `SPSEMS_DEPARTMENT_MODEL` rather than importing from `institutions` directly, avoiding a circular import between `core` and `institutions`. | — | — |
| 11 | — | `core` defines the `Scope` data class with per-role department sets. The `accounts` app builds `Scope` instances via the `SPSEMS_SCOPE_BUILDER` callable setting. The base API view populates `request.scope` after authentication so all downstream views can read scope without re-querying. | — | — |
| 12 | — | Base API views in `core` activate tenant context (setting the current institution on the thread-local or context variable) after authentication completes, not in middleware. This keeps tenant activation tied to an authenticated request rather than to a session cookie or header alone. | — | — |
| 13 | — | `User` is not a tenant model. Account selectors always filter by institution explicitly. The composite username format is `<INSTITUTION_CODE>:<normalised_id>` for institutional accounts and `platform:<email>` for Platform Admins, ensuring uniqueness across tenants in a shared user table. | — | — |
| 14 | — | Two database roles: `spsems_migrator` owns all tables (used by migrations); `spsems_app` is the application role used at runtime. Row-Level Security is enabled on every table with a single permissive policy for `spsems_app`, wired via a `post_migrate` signal hook. A `manage.py check_rls` management command enforces full RLS coverage and fails CI if any table is missing a policy. | — | — |
| 15 | — | The Django database backend uses psycopg 3 with `prepare_threshold` set to `None`. This disables server-side prepared statements, which are incompatible with the Supabase transaction pooler (PgBouncer in transaction mode). | — | — |
| 16 | — | JWT access tokens include a `tv` (token version) claim and an `amr` (authentication method reference) claim. Refresh token reuse is detected and triggers revocation of the entire token family for the affected session, preventing token-replay attacks. | — | — |
| 17 | — | A global `SPSEMS_REQUEST_GUARDS` list of guard callables enforces cross-cutting security invariants on every authenticated request: MFA completion for privileged roles (Platform Admin, Institution Admin, HOD) and verified email for Institution Admins. Individual views may declare named exemptions for flows such as MFA enrolment and email verification. | — | — |
| 18 | — | A single unified `OneTimeCode` model handles activation codes, password-reset codes, and email-verification tokens. Celery tasks that dispatch emails generate link tokens internally and place only opaque IDs on the queue, so no sensitive token value ever travels through the message broker. | — | — |
| 19 | — | All file storage uses private buckets only; there are no publicly readable storage URLs. Institution branding assets are uploaded via an authenticated API endpoint (5 MB maximum, server-side re-encoded to strip metadata). Access URLs are 24-hour signed URLs; the application caches them for 1 hour to reduce signing overhead. | — | — |
| 20 | — | The projects lifecycle service uses a condition/on-enter hook registry keyed by transition name. Conditions and hooks are registered explicitly; any transition that references an unregistered condition or hook fails closed (raises an error) rather than silently allowing the transition. | — | — |
| 21 | — | A development-only `demo` Django app holds `seed_demo` and `seed_scale` management commands for populating local and staging environments with realistic data. The `demo` app is excluded from `INSTALLED_APPS` in production settings. | — | — |
| 22 | — | Phase ordering was revised to fix dependency order: the `institutions` app is scaffolded before the custom `User` model; the `notifications` app is introduced before milestone reminders. Deployment and Sentry error-tracking phases are included explicitly. | — | — |
| 23 | — | Breached-password checking uses the Have I Been Pwned k-anonymity range API. The check has a 2-second HTTP timeout and fails open: if the HIBP service is unreachable the password is accepted and the failure is logged, so a third-party outage never blocks sign-in or account activation. | — | — |
| 24 | — | Account lockout uses `django-axes` with progressive cool-off: each successive lockout doubles the cool-off period starting at 15 minutes, capped at 24 hours, if the installed version supports a callable `AXES_COOLOFF_TIME`. If not, a fixed 15-minute cool-off is used as a fallback. | — | — |
| 25 | — | Additional runtime libraries added to the dependency set: `python-json-logger` (structured logging), `reportlab` (PDF generation), `openpyxl` (Excel export), `firebase-admin` (push notifications), `filetype` (file magic-byte validation), `clamd` (ClamAV malware scanning). Test-double libraries: `moto` (AWS S3 mocking), `responses` (HTTP request mocking). | — | — |
| 26 | — | `SECURE_HSTS_PRELOAD` is intentionally `False` in staging and production settings. HSTS is enforced with a full 1-year max-age in production, but the domain is not committed to the browser preload list; preload submission is a deliberate, manual step to be taken only once the production domain is stable. Django's `security.W021` deployment-check warning is accepted as a documented exception rather than silenced, so the underlying advice remains visible. | — | — |

---

## Open Questions (Business & Policy)

The following questions require a decision from the product owner or business analyst before the relevant phase can be finalised. Owners and status are left blank until decisions are confirmed; resolved items will be moved to the decisions table above.

| # | Question | Owner | Status |
|---|----------|-------|--------|
| 1 | **Subdomain / institution code confirmation:** What is the exact subdomain pattern for the web client (e.g. `<code>.spsems.app`) and the institution code format for the mobile client? Are codes auto-generated or manually assigned? | | Open |
| 2 | **Email provider:** Which transactional email provider will be used (e.g. Resend, SendGrid, AWS SES)? Are there rate limits or domain verification requirements that affect the activation and password-reset flows? | | Open |
| 3 | **Push notifications in v1:** Are push notifications (Firebase Cloud Messaging) in scope for the initial production release (v1), or deferred to a later version? | | Open |
| 4 | **Data retention periods:** What are the retention periods for audit logs, one-time codes, session tokens, uploaded files, and project records after a project is closed or an institution is deactivated? | | Open |
| 5 | **Report formats and report list:** Which reports must be available at launch (e.g. project list, grade summary, audit export)? Must reports be available in both PDF and Excel formats, or is one format sufficient per report type? | | Open |
| 6 | **External examiners and co-supervisors:** Are external examiners (from outside the institution) or co-supervisors (joint supervision across departments or institutions) in scope? If so, what roles and permissions apply? | | Open |
| 7 | **Cross-department supervision:** Can a supervisor from Department A supervise a student in Department B within the same institution? If so, how is the supervisor's scope and visibility determined? | | Open |
| 8 | **Approval above HOD:** Is there an approval step above HOD level (e.g. Dean or Institution Admin sign-off) before grades are published? If so, which roles are authorised and what is the escalation path? | | Open |
| 9 | **Institutions without a faculty tier:** When an institution operates without faculties, all departments belong to the hidden default faculty. Should the faculty tier be entirely invisible in the UI and API responses for such institutions, or exposed as a single unlabelled tier? | | Open |
| 10 | **Activation slip distribution:** How are activation code slips distributed to students who have no email address on record — printed and handed out, exported as CSV, or another mechanism? Who is responsible for this process? | | Open |
| 11 | **Project rejection, resubmission, deferral, withdrawal, and topic-change rules:** What are the exact business rules and allowed transitions for each of these lifecycle events? Which roles can trigger each transition, and are there time-window or approval constraints? | | Open |
| 12 | **Owner decisions 1–10 (Section 2 of the requirements document):** A set of outstanding owner decisions referenced in Section 2 of the requirements document have not yet been confirmed. These must be resolved before the affected phases are started. | | Open |
| 13 | **Supervisor on evaluation panel:** Can the student's assigned supervisor be a member of the evaluation panel that scores the student's project? If not, how is the conflict-of-interest exclusion enforced? | | Open |
| 14 | **Student score visibility before grading is complete:** At what point, if any, can a student see individual scores or panel feedback before the HOD has signed off on the final grade? | | Open |
| 15 | **Grade scale and weighting defaults:** What is the default grade scale (e.g. 0–100, letter grades, GPA points) and default weighting between supervisor assessment, panel score, and written report? Are these configurable per institution or fixed platform-wide? | | Open |
| 16 | **Post-sign-off grade corrections:** After an HOD signs off on a grade, under what circumstances can a correction be made? Which roles can initiate a correction, and is a second sign-off required? | | Open |
