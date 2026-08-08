# EBSMS Development Plan — Phases

Ebenezer Educational Centre Management System (EBSMS)
Master implementation plan derived from the OPENCODE PROMPT BOOK, Volumes 1–20.

## 1. Scope

**Included** (spec Volumes 1–20, minus omissions):
- Foundation & Design System (Vol 2)
- Authentication, Users, Roles & Permissions (Vol 3)
- Dashboard (Vol 4)
- Academic Management (Vol 5)
- Guardian + Admission + Student Management (Vol 6)
- Teacher Management (Vol 7) + Dedicated Teacher Workspace
- Attendance (Vol 8)
- Examination & Results (Vol 9)
- Promotion (Vol 10)
- Finance (Vol 12)
- Library (Vol 13)
- HR (Vol 16)
- Analytics (Vol 18)
- Reports, Documents, Audit, Settings/Security/Backup (Vol 1, Vol 20)

**Excluded** (as requested by the user):
- Communication system (Vol 11, 19)
- Parent & Student Portals (Vol 17)
- Inventory (Vol 15)
- Transport (Vol 14)

## 2. Target App Architecture

```
ebenezer_sms/
├── config/            # settings.py (dev/prod via DJANGO_ENV), urls, wsgi/asgi
├── core/              # BaseModel, AuditLog, utils, file mgmt, error pages, health
├── accounts/          # CustomUser, Role, auth, user mgmt, activity tracking
├── dashboard/         # command center
├── academics/         # AcademicYear, Term, Level, ClassRoom, Subject, assignments
├── students/          # Guardian, AdmissionApplication, Student, Enrollment, Documents
├── teachers/          # Teacher, assignments, documents
├── teacher_workspace/ # role-gated teacher dashboard (attendance + results entry)
├── attendance/        # student + teacher attendance
├── results/           # Assessments, Examinations, Results, Grades, Report Cards
├── promotions/        # promotion engine, progression history, rules
├── finance/           # fees, payments, receipts, discounts
├── library/           # catalogue, members, issues, fines
├── hr/                # staff, departments, leave, performance, payroll foundation
├── analytics/         # intelligence dashboards, risk/recommendation foundation
├── reports/           # central report center + export service
├── settings_app/      # SchoolProfile, settings, security UI, audit UI, backup/restore
├── templates/ static/ media/ requirements/ utils/
└── manage.py  .env  README.md
```

Stack: Python 3.13+ (venv = 3.14.6), Django latest stable, SQLite (dev) / PostgreSQL (prod),
crispy-forms + crispy-bootstrap5, django-filter, pillow, python-dotenv, whitenoise,
widget-tweaks; Bootstrap 5, Font Awesome, Bootstrap Icons, Chart.js, DataTables, Select2,
Flatpickr, SweetAlert2. WeasyPrint added at the reports phase. DRF/Celery reserved for future.

## 3. Phases & Completion Criteria

### Phase 0 — Project Foundation & Configuration
- Init `config/` with split settings (base/development/production), `.env` via python-dotenv, `requirements/`.
- Create `core` (with `BaseModel`: created_at/updated_at/is_active + soft-delete) and `accounts`.
- Define `CustomUser` + `Role` **before first migration**; set `AUTH_USER_MODEL`.
- Configure static/media, templates structure, whitenoise, Crispy Forms (bootstrap5), timezone.
- Error pages (400/403/404/500) with branding.
- Run migrations; create superuser.
- **Done when:** server starts, migrations pass, base layout renders, no config errors.

### Phase 1 — Design System & Reusable UI Framework
- `theme.css` with centralized variables (primary #4a1b1b, secondary #4a1b1b, accent #C65353,
  sidebar #4a1b1b, surface #FAF3F3, etc.).
- `base.html` + components: navbar, collapsible sidebar (280px/80px, localStorage persistence,
  mobile overlay), footer (`© Ebenezer Educational Centre 2026`), cards, buttons (incl. loading
  states), alerts, modals, pagination, breadcrumbs, empty states, tables.
- `static/js/sidebar.js`, `main.js`.
- **Done when:** all future pages can reuse components; responsive; consistent theme.

### Phase 2 — Authentication, Users, Roles & Permissions
- Premium custom login (two-column: purple-gradient brand panel + login card), logout, password
  reset/change, profile page.
- User management CRUD (search/filter/roles/status/deactivate/reset), profile picture handling.
- Dynamic `Role` + permissions, `permissions.py` helpers/decorators; seed Principal (full) &
  Assistant Principal (limited).
- Signals: login/logout/failed-login tracking; account status enforcement.
- **Done when:** auth works, roles restrict access, 403 on unauthorized, tests pass.

### Phase 3 — Dashboard & Command Center
- `DashboardService` with real aggregation queries (students, teachers, classes, attendance).
- Stat cards (animated counters, skeleton/empty/error states), Chart.js charts (enrollment
  growth, gender, class population, attendance trend), recent-activity feed (from AuditLog),
  notifications widget, permission-filtered quick actions.
- Context processor for current academic year/term/school info; role-based views.
- **Done when:** all stats are real DB data, no hardcoded figures.

### Phase 4 — Academic Management
- `AcademicYear` (single active enforced), `Term` (single current), `SchoolLevel`, `ClassRoom`,
  `Subject`, `ClassAssignment`, `SubjectAssignment`.
- Full CRUD + activate/archive, validation (no duplicates), services, search/filter/pagination,
  Crispy Forms, permissions, audit.
- **Done when:** academic structure is fully manageable and reusable by all later modules.

### Phase 5 — Guardian, Admission & Student Management
- `Guardian`, `StudentGuardian` (multi-guardian, primary contact), `AdmissionApplication`
  (Pending→Approved→Rejected→Completed→register).
- `Student` (personal/education/medical), auto admission number `EBS-YYYY-XXXX`,
  `StudentEnrollment` history (never overwrite), `StudentDocument` (secure upload/download).
- Premium student profile with tabs (Overview, Academic, Attendance, Results, Documents,
  Activity Timeline); advanced search; bulk export/archive.
- **Done when:** admission→registration→enrollment workflow works end-to-end, history
  preserved, tests pass.

### Phase 6 — Teacher Management & Teacher Workspace
- `Teacher` with auto employee ID `EBS-TCH-YYYY-XXXX`, documents, assignments
  (`TeacherClassAssignment`, `TeacherSubjectAssignment`) with uniqueness rules.
- Premium profile with tabs; search/filter; CRUD; permissions; audit.
- `teacher_workspace`: role-gated dashboard showing assigned classes/subjects for current year,
  linking to attendance recording and score entry (used in Phases 7–8).
- **Done when:** teacher lifecycle + workspace ready.

### Phase 7 — Attendance Management
- `AttendanceStatus`, `StudentAttendance` (unique per student/day — duplicates blocked),
  `TeacherAttendance`.
- Daily recording UI (select class+date → load students → mark-all-present + quick status
  buttons), keyboard/mobile friendly.
- Attendance dashboard + charts, monthly summaries, reports + export; attendance tab on student
  profile.
- **Done when:** recording, editing, history, analytics, and exports all work.

### Phase 8 — Examination & Results Management
- `AssessmentType` (CA vs Exam weights), `Examination`, `StudentResult`, `GradeScale`
  (Ghana A–F), `GradeCalculator`.
- Teacher score entry (year→term→class→subject→load students→CA/Exam→auto total/grade),
  validation (0–100).
- Approval workflow (Draft→Submitted→Reviewed→Approved→Published).
- Class performance dashboard, report cards (branded, printable PDF via WeasyPrint), exports,
  student profile Results tab.
- **Done when:** entry → grading → approval → publishing → report card chain works.

### Phase 9 — Promotion & Academic Progression
- `Promotion`, `StudentProgressHistory`, `ClassProgression` mapping, `PromotionSetting`
  (min avg/attendance), `PromotionRuleEngine`.
- Dashboard, preparation (eligible candidates), individual + bulk promotion,
  repeat/graduate/transfer, approval workflow, automatic enrollment update.
- Promotion reports/exports; Academic Journey timeline on student profile.
- **Done when:** promote/repeat/graduate workflows update enrollment and preserve history.

### Phase 10 — Finance & Payment Management
- `FeeCategory`, `FeeStructure` (unique per class/term/category), `StudentFee` (+ discounts),
  `Payment`, `Receipt` (auto `EBS-REC-YYYY-XXXX`), printable receipts.
- Payment entry with outstanding balance display; finance dashboard + charts; reports/exports;
  student Finance tab; audit + soft-delete on financial records.
- **Done when:** fees assigned → payment → receipt → balance tracking → reports all work.

### Phase 11 — Library Management
- `BookCategory`, `Author`, `Publisher`, `Book`, `BookInventory`, `LibraryMember`, `BookIssue`,
  `LibraryFine`.
- Catalogue cards + search, issue/return workflow, `FineCalculator`, overdue management,
  barcode/QR foundation.
- Dashboard, analytics, reports/exports; library sections on student/teacher profiles.
- **Done when:** catalogue → issue → return → fine → reports flow works.

### Phase 12 — HR Management
- `Department`, `Position`, `StaffProfile`, `StaffAssignment`, `StaffDocument`,
  `StaffAttendance`, `LeaveRequest` (approval workflow), `PerformanceReview`, `SalaryStructure`
  + `PayrollCalculator` foundation.
- Staff dashboard, leave dashboard, payroll view, reports/exports.
- **Done when:** staff lifecycle, leave approvals, and payroll calculation foundation work.

### Phase 13 — Analytics & Intelligence
- `AnalyticsService` covering academic, attendance, finance, staff, library intelligence
  dashboards.
- `StudentRiskPrediction` + `RecommendationEngine` foundations (rule-based, no ML yet).
- Aggregation-based queries, charts, exports; permission-gated; audit; background-task
  foundation (Celery optional/future).
- **Done when:** dashboards surface real cross-module insights.

### Phase 14 — Reports Center & Document Management
- `reports` app: central hub aggregating per-module reports, unified PDF/Excel/CSV export
  service, printable branded documents.
- Shared `Document`/file management service in `core` (secure uploads, MIME/size validation,
  protected downloads).
- **Done when:** any listed report is one click away with consistent branded output.

### Phase 15 — System Settings, Security, Backup & Production Readiness
- `SchoolProfile` (branding/logo/motto), `AcademicConfiguration`, `SystemPreference`,
  `UserPreference`, `PasswordPolicy`, `LoginActivity`, Two-Factor foundation, `AuditLog` UI
  (search/filter/export), `BackupRecord` + backup/restore engine, maintenance mode, system
  health dashboard.
- Production hardening (secure cookies, headers, env-based secrets), logging config,
  deployment guide (Gunicorn/Nginx/PostgreSQL), `.env` template.
- **Done when:** backup/restore works, security dashboard live, audit browsable, deployment
  documented.

### Phase 16 — Final QA, Testing & Documentation
- Full test suite green across all apps (models/forms/views/services/workflows), security
  review, performance pass, responsive/UI review, bug fixes.
- Seed fixtures: roles, school levels, classes, subjects, grade scale, default settings.
- README + technical/user docs (install, config, deploy, module guides).
- **Done when:** Volume 1 §105 production-readiness checklist is satisfied.

## 4. Cross-Cutting Rules (applied to every phase)
- **Dependency order:** Users → Academics → Guardians/Students → Attendance → Exams/Results →
  Promotion → Reports (each phase depends on the prior).
- No incomplete features; every button/form/page functional; Crispy Forms on all forms; purple
  theme + footer on every page; permissions + audit on every module; search/filter/pagination +
  exports on every list; business logic in `services.py`;
  `select_related`/`prefetch_related` + pagination for performance.
