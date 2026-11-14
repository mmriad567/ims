# Institute Management System (IMS)

**Project Report — Magura Polytechnic Institute**

A web-based Institute Management System built with **Django 6** that digitizes the
day-to-day academic operations of a polytechnic institute: user and role management,
section-wise class sessions, student attendance, exam marks, GPA calculation, and
printable PDF reports.

---

## 1. Abstract

Manual academic record keeping is slow, error-prone, and difficult to audit. This
project provides a centralized, role-based platform where administrators manage
academic structure, teachers record attendance and marks, and students view their own
attendance percentages, grades, and GPA. All reports can be exported as professionally
formatted PDF documents with signature blocks, making the system suitable for real
institutional use.

---

## 2. Objectives

- Replace paper-based attendance and mark registers with a secure digital system.
- Enforce role-based access so each user only sees data relevant to them.
- Automate attendance percentage and GPA calculation using the **BTEB** grading scale.
- Generate printable attendance and result transcripts as PDF.
- Provide a clean, responsive interface that works on desktop and mobile.
- Ship with automated tests covering models, business logic, and views.

---

## 3. Technology Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.14 |
| Framework | Django 6.1.2 |
| Database | SQLite (development) |
| Frontend | Django Templates, Tailwind CSS (CDN) |
| Interactivity | HTMX 2 |
| Icons / Fonts | Phosphor Icons, Inter |
| PDF Generation | ReportLab 5 |
| Images | Pillow |

---

## 4. Project Structure

```
ims/
├── config/                 # Project configuration
│   ├── settings.py         # Apps, auth, database, static files
│   ├── urls.py             # Root URL routing + login/logout
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── accounts/           # Custom User, StudentProfile, TeacherProfile
│   ├── academics/          # Department, Semester, Section, Subject
│   ├── attendance/         # ClassSession, Attendance, services, views
│   ├── results/            # Exam, Mark, GPA services, views
│   └── core/               # Dashboards, role decorator, PDF utilities
├── templates/              # All HTML templates (base, dashboards, modules)
├── static/images/          # Institute logo assets
├── seed_demo.py            # One-command demo data generator
├── manage.py
└── requirements.txt
```

---

## 5. Functional Modules

### 5.1 Accounts & Authentication

- Custom `User` model that authenticates with **email instead of username**.
- Three roles: `admin`, `teacher`, `student`.
- Emails are normalized to lowercase and protected by a case-insensitive unique
  constraint (`UniqueConstraint(Lower('email'))`).
- Custom `UserManager` validates role and email, hashes passwords, and forces
  privilege flags off for normal users.
- Email-based login form (`EmailAuthenticationForm`) and session logout.
- Separate `StudentProfile` and `TeacherProfile` records linked one-to-one to users.

### 5.2 Academics

- `Department` — e.g. `CMT` (Computer Science & Technology).
- `Semester` — numbered 1–8 within a department.
- `Section` — `A`/`B`/`C` and `1st`/`2nd` shift within a semester.
- `Subject` — theory or practical, linked to a semester, with many-to-many teachers.
- Uniqueness constraints prevent duplicate departments, semesters, sections,
  and subject codes.

### 5.3 Attendance

- `ClassSession` represents one class period for a subject/section/date and is
  unique per `(section, date, period_no)`.
- `Attendance` stores one status per student per session: `present`, `late`, or
  `absent`.
- Creating a session **pre-populates attendance as absent** for all active students
  inside a single atomic transaction.
- Teacher workflow:
  1. View only assigned subjects.
  2. Create a class session (date + period).
  3. Mark attendance; each toggle is saved instantly via **HTMX**.
- Student workflow:
  1. View attendance percentage for every subject in their semester.
  2. Drill into a subject to see date/period/status history.
  3. Download a PDF attendance report.
- `Late` counts as attended when computing percentage.

### 5.4 Results & GPA

- `Exam` supports `midterm`, `final`, and `practical` types with a configurable
  total mark.
- `Mark` stores the obtained score per student and supports an `is_absent` flag.
- Teachers enter or edit marks for all students of a section using a **Django
  model formset**.
- Grading follows the BTEB scale:

  | Percentage | Grade | Point |
  |-----------:|:-----:|------:|
  | ≥ 80 | A+ | 4.00 |
  | ≥ 75 | A | 3.75 |
  | ≥ 70 | A- | 3.50 |
  | ≥ 65 | B+ | 3.25 |
  | ≥ 60 | B | 3.00 |
  | ≥ 55 | B- | 2.75 |
  | ≥ 50 | C+ | 2.50 |
  | ≥ 45 | C | 2.25 |
  | ≥ 40 | D | 2.00 |
  | < 40 | F | 0.00 |

- **Subject GPA** is the average of grade points across exams; any `F` forces the
  subject GPA to `0.00`.
- **Overall GPA** is the average of subject GPAs; any failed subject forces the
  overall GPA to `0.00`.
- Students see a subject-wise result summary and an exam-wise breakdown per subject.
- Students can download a PDF transcript.

### 5.5 Dashboards

`apps/core/views.py` routes each authenticated user to a role-specific dashboard:

- **Admin** — links to Django Admin for user/academic management.
- **Teacher** — shortcuts to assigned subjects and exam mark entry.
- **Student** — shortcuts to attendance and results.

### 5.6 PDF Reports

`apps/core/pdf_utils.py` provides reusable ReportLab helpers:

- Institute header with title, subtitle, and separator rule.
- Modern tables with colored headers, alternating rows, and horizontal-only borders.
- Automatic generation timestamp.
- Optional signature lines (Class Teacher / Principal or Head of Department).
- A4 page size with consistent margins.

Used by:

- Attendance report (`/student/attendance/<subject_id>/pdf/`)
- Overall result transcript (`/student/result/pdf/`)

---

## 6. Database Schema (Key Relationships)

```
Department 1───* Semester 1───* Section 1───* StudentProfile
                        │
                        └──* Subject *───* TeacherProfile

Subject 1───* ClassSession 1───* Attendance *───1 StudentProfile

Subject 1───* Exam 1───* Mark *───1 StudentProfile

User 1───1 StudentProfile
User 1───1 TeacherProfile
```

Key constraints:

- One user per student/teacher profile.
- Unique roll number and registration number per student.
- Unique `(section, date, period_no)` for a class session.
- Unique `(session, student)` attendance.
- Unique `(exam, student)` mark.
- Unique `(subject, section, exam_type, name)` exam identity.

---

## 7. Security & Access Control

- `login_required` on every functional view.
- `role_required` decorator returns **403 Forbidden** when a user's role does not
  match the view, and is applied in addition to `login_required`.
- Teacher queries are scoped to their own profile: a teacher cannot view another
  teacher's subjects or sessions (404 on foreign sessions).
- Students can only access subjects from their own semester.
- All state-changing endpoints use POST and Django's CSRF protection.
- Passwords are hashed through Django's authentication framework.

> **Production note:** `settings.py` currently uses `DEBUG = True`, an embedded
> `SECRET_KEY`, an empty `ALLOWED_HOSTS`, and SQLite. Before deployment, move secrets
> to environment variables, set `DEBUG = False`, configure `ALLOWED_HOSTS`, switch to
> a production database, run `collectstatic`, and enable HTTPS/secure cookies.

---

## 8. Testing

The project includes **71 automated tests** across five apps:

| Test module | Coverage focus |
|-------------|----------------|
| `apps/accounts/tests.py` | User creation, email normalization, uniqueness, superuser flags, profiles, subject assignment |
| `apps/academics/tests.py` | Model constraints, validators, string representations |
| `apps/core/tests.py` | Login/logout, dashboard access, role routing |
| `apps/attendance/tests.py` | Session/attendance constraints, transactional service, summary math |
| `apps/attendance/tests_views.py` | Teacher ownership, HTMX toggle, student pages, PDF response |
| `apps/results/tests.py` | Grade boundaries, exam result, subject GPA, overall GPA |
| `apps/results/tests_views.py` | Mark entry formset, role protection, result pages, PDF response |

Run the suite with:

```bash
python manage.py test
```

---

## 9. Setup & Installation

### Prerequisites

- Python 3.12+ (developed on Python 3.14)
- pip

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/mmriad567/ims.git
cd ims

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations
python manage.py migrate

# 5. (Optional) Load demo data
python seed_demo.py

# 6. Run the development server
python manage.py runserver
```

Open `http://127.0.0.1:8000/` and sign in.

### Demo Accounts

Created by `seed_demo.py` (password `password123` for all):

| Role | Email |
|------|-------|
| Teacher | `karim@magura.com` |
| Teacher | `rahim@magura.com` |
| Teacher | `jamal@magura.com` |
| Student | `123456@student.magura.com` |

To create an administrator:

```bash
python manage.py createsuperuser
```

> The seeder clears existing non-superuser data before generating departments,
> sections, teachers, subjects, attendance, exams, and marks for every subject.

---

## 10. URL Overview

| Method | URL | Access | Purpose |
|--------|-----|--------|---------|
| GET/POST | `/login/` | Public | Email login |
| POST | `/logout/` | Authenticated | Logout |
| GET | `/` | All roles | Role-based dashboard |
| GET | `/teacher/subjects/` | Teacher | Assigned subjects |
| GET/POST | `/teacher/session/create/<subject_id>/` | Teacher | Create class session |
| GET | `/teacher/session/<session_id>/` | Teacher | Take attendance |
| POST | `/teacher/attendance/<attendance_id>/toggle/` | Teacher | HTMX status update |
| GET | `/student/attendance/` | Student | Attendance summary |
| GET | `/student/attendance/<subject_id>/` | Student | Attendance detail |
| GET | `/student/attendance/<subject_id>/pdf/` | Student | Attendance PDF |
| GET | `/teacher/exams/` | Teacher | Exam list |
| GET/POST | `/teacher/exams/<exam_id>/marks/` | Teacher | Enter marks |
| GET | `/student/result/` | Student | Overall result |
| GET | `/student/result/<subject_id>/` | Student | Subject result detail |
| GET | `/student/result/pdf/` | Student | Result transcript PDF |
| GET | `/admin/` | Admin | Django Admin |

---

## 11. Design Highlights

- **Service layer separation** — attendance and GPA logic lives in `services.py`,
  keeping views thin and business rules testable.
- **Atomic writes** — session creation and attendance pre-population run inside a
  transaction; a failure rolls back cleanly.
- **Consistent UI** — shared `base.html` with a sticky navbar, role-aware navigation,
  active-link highlighting, flash messages, and an orange/slate theme.
- **Responsive layout** — Tailwind utility classes and a mobile-friendly grid.
- **Reusable PDF toolkit** — one place controls headers, tables, footers, and
  signatures for every report.
- **Data integrity first** — database-level uniqueness constraints back up
  application-level validation.

---

## 12. Limitations

- No semester promotion or graduation workflow.
- No timetable/scheduling module; sessions are created manually.
- Marks/GPA treat all exams equally (no credit weighting).
- Administrator features rely on Django Admin rather than a custom UI.
- No email notifications, file uploads, or audit logs.
- Single-institute configuration; multi-tenant support is not implemented.

---

## 13. Future Enhancements

- Custom admin dashboard with analytics and charts.
- Automatic GPA publication and result approval workflow.
- Bulk student/teacher import from CSV or Excel.
- Notification system for low attendance and published results.
- Role-based audit trail for mark and attendance changes.
- REST API for mobile clients.
- Dockerized deployment with PostgreSQL and environment-based configuration.
- Two-factor authentication and password reset via email.

---

## 14. Conclusion

The Institute Management System delivers a complete, tested, and user-friendly
foundation for managing academic records at a polytechnic institute. It demonstrates
clean Django architecture, strong data-integrity guarantees, role-based security,
transactional business logic, and polished PDF reporting. The modular design makes it
straightforward to extend toward a full production deployment.

---

## Author

**Riad Hossain**
GitHub: [@mmriad567](https://github.com/mmriad567)
