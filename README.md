# Employee Management & Payroll System

A full-stack HR project: administrators manage employees, departments, attendance, leave, salaries and payroll; employees log in to see their own attendance, leave, payslips and reviews.

**Stack:** Python 3.12 · Django · Django REST Framework · PostgreSQL · React 18 (Vite) · Recharts · ReportLab (PDF payslips)

---

## 1. Architecture

```
 Browser (React SPA, http://localhost:5173)
        │   JSON over HTTP, header:  Authorization: Token <key>
        ▼
 Django REST Framework API (http://localhost:8000/api)
   ├─ accounts     login / logout / me / change-password, custom User with a role
   ├─ employees    Department + Employee (one login account per employee)
   ├─ attendance   daily records, employee self check-in/out
   ├─ leaves       apply → approve/reject workflow
   ├─ payroll      salary structures, payroll calculation, PDF payslips
   ├─ performance  1-5 reviews
   └─ reports      dashboard numbers + report endpoints for charts
        ▼
 PostgreSQL
```

**How access control works:** every user has a `role` (`ADMIN` or `EMPLOYEE`). Two small helpers in `backend/apps/common` do all the work:
`IsAdminOrReadOnly` (anyone logged in may read, only admins may write) and `OwnerScopedMixin` (employees only ever receive their own rows). The React app also hides pages by role, but the **server is what actually enforces it**.

## 2. Folder structure and what each file is for

```
employee-payroll-system/
├── README.md                      this file
├── .gitignore                     keeps .env, venv, node_modules out of Git
├── docs/postman_collection.json   import into Postman to try every endpoint
├── backend/
│   ├── manage.py                  Django command line (runserver, migrate, test)
│   ├── requirements.txt           Python dependencies (pinned)
│   ├── .env.example               template for secrets/settings → copy to .env
│   ├── config/
│   │   ├── settings.py            all settings; secrets come from environment variables
│   │   ├── urls.py                top-level URL map (/api/...)
│   │   └── wsgi.py / asgi.py      entry points for production servers
│   └── apps/
│       ├── common/                pagination, permissions, owner-scoping mixin, weekday helper, test helpers
│       ├── accounts/              User model (role), login/logout/me/change-password
│       ├── employees/             Department, Employee models + API; management/commands/seed_demo.py
│       ├── attendance/            Attendance model + API (+ check-in / check-out)
│       ├── leaves/                LeaveRequest model + approval workflow
│       ├── payroll/               models.py (SalaryStructure, Payroll), services.py (calculation rules),
│       │                          payslip.py (PDF), views.py (process / mark-paid / payslip)
│       ├── performance/           PerformanceReview model + API
│       └── reports/               dashboard + report endpoints (no database tables of its own)
│           (each app has: models.py, serializers.py, views.py, urls.py, admin.py, tests.py, migrations/)
└── frontend/
    ├── package.json               JavaScript dependencies and scripts
    ├── vite.config.js             dev server + test configuration
    ├── .env.example               VITE_API_URL (where the API lives)
    └── src/
        ├── main.jsx / App.jsx     start-up and route table (with role guards)
        ├── api.js                 axios client: adds the token, handles 401, parses API errors, downloads files
        ├── auth.jsx               login state shared by the whole app
        ├── styles.css             all styling (responsive, sidebar collapses on phones)
        ├── components/            Layout (sidebar), CrudPage (table+search+filters+pagination+form), Field, Modal, Pagination, Badge, StatCard
        ├── pages/                 Login, Dashboard, Employees, Departments, Attendance, Leaves, SalaryStructures, Payroll, Performance, Reports
        └── __tests__/             frontend tests
```

## 3. Database design (PostgreSQL)

| Table | Key columns | Constraints |
|---|---|---|
| `accounts_user` | username, password hash, role | username unique |
| `employees_department` | name, description | name unique |
| `employees_employee` | user (1-to-1), employee_id (EMP0001…), names, email, phone, DOB, department (FK), designation, date_of_joining, status | employee_id & email unique; department `PROTECT` (can't delete a department that has people) |
| `attendance_attendance` | employee (FK), date, status, check_in, check_out | **unique (employee, date)** |
| `leaves_leaverequest` | employee (FK), type, start/end date, reason, status, reviewed_by, reviewed_at | CHECK end_date ≥ start_date |
| `payroll_salarystructure` | employee (1-to-1), basic, hra, conveyance, other allowances, pf %, tax %, professional tax, other deductions | all money ≥ 0, percentages 0-100 |
| `payroll_payroll` | employee (FK), month, year, working/unpaid days, every earning & deduction line, net_salary, status, paid_at | **unique (employee, month, year)** |
| `performance_performancereview` | employee (FK), reviewer, period, rating 1-5, text fields | CHECK period_end ≥ period_start |

Money uses `DecimalField(12, 2)` - never floats. Each payroll row stores the **calculated numbers**, so old payslips never change if a salary structure is edited later.

## 4. Roles

| Action | Administrator | Employee |
|---|---|---|
| Employees, departments, salary structures, performance reviews | create / read / update / delete | read **own** only |
| Attendance | full control | read own, check in / check out |
| Leave | approve / reject, add on behalf of anyone | apply, edit/cancel own **pending** requests |
| Payroll | process, mark paid, delete drafts | read own **paid** payslips, download PDF |
| Reports + company dashboard | yes | personal dashboard only |

## 5. Payroll rules (see `backend/apps/payroll/services.py`)

* **Working days** = Monday-Friday in the month.
* **Unpaid days** = absent working days + approved *Unpaid* leave days + working days before the joining date + 0.5 per half day. A day is never counted twice.
* **Gross** = basic + HRA + conveyance + other allowances.
* **Unpaid-day deduction** = gross ÷ working days × unpaid days.
* **PF** = basic × PF %. **Income tax** = gross × tax %. Plus fixed professional tax and other deductions.
* **Net** = gross − all deductions (never below 0).
* Days with *no* attendance record are treated as paid, so record absences. Re-processing a month recalculates **drafts only**; paid payroll is frozen.

## 6. Prerequisites

Python 3.11+ · Node.js 18+ · PostgreSQL 14+ · Git

## 7. Setup

### 7.1 Database
```bash
psql -U postgres
```
```sql
CREATE USER hr_user WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE hr_payroll OWNER hr_user;
\q
```

### 7.2 Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows PowerShell:  venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env              # Windows:  copy .env.example .env
```
Edit `.env`: put your database password in `DB_PASSWORD` and generate a secret key:
```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```
Paste the output after `DJANGO_SECRET_KEY=`. Then:
```bash
python manage.py migrate
python manage.py seed_demo --password "pick-a-demo-password"   # optional sample data
python manage.py runserver                                     # http://localhost:8000
```
`seed_demo` creates the user `admin` plus 8 employees (e.g. `arun.kumar`, `priya.raman`), all with the password you chose. Without `--password` it reads `SEED_PASSWORD` or generates and prints one. To create your own administrator instead: `python manage.py createsuperuser`.

### 7.3 Frontend (new terminal)
```bash
cd frontend
npm install
cp .env.example .env              # only needed if your API is not at http://localhost:8000/api
npm run dev                       # http://localhost:5173
```
Sign in as `admin` (administrator) or `arun.kumar` (employee).

## 8. Running the automated tests
```bash
cd backend && python manage.py test        # 39 tests; Django creates and deletes a throw-away test database
cd frontend && npm test
```
The DB user needs the `CREATEDB` privilege for tests (`ALTER USER hr_user CREATEDB;`).

## 9. Testing the API (Postman or curl)

**Postman:** *Import* → `docs/postman_collection.json`. Edit the password in the **Login** request, press Send - its test script stores the token in the `token` variable and every other request uses it.

**curl:**
```bash
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login/ -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"YOUR_SEED_PASSWORD"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

curl -H "Authorization: Token $TOKEN" "localhost:8000/api/employees/?search=priya&page_size=5"
curl -X POST -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"month":10,"year":2026}' localhost:8000/api/payroll/process/
curl -H "Authorization: Token $TOKEN" -o payslip.pdf localhost:8000/api/payroll/1/payslip/
```

| Endpoint | Methods |
|---|---|
| `/api/auth/login/` `logout/` `me/` `change-password/` | POST / POST / GET / POST |
| `/api/departments/` · `/api/employees/` (+`me/`) | list, create, retrieve, update, delete |
| `/api/attendance/` (+`check-in/`, `check-out/`) | filters: `employee, status, date, date_from, date_to, month, year` |
| `/api/leaves/` (+`{id}/approve/`, `{id}/reject/`) | filters: `status, leave_type, employee` |
| `/api/salary-structures/` | CRUD |
| `/api/payroll/` (+`process/`, `{id}/mark-paid/`, `{id}/payslip/`) | list/retrieve/delete-draft |
| `/api/performance-reviews/` | CRUD |
| `/api/dashboard/` · `/api/reports/{headcount,attendance,payroll,leaves}/` | GET |

All list endpoints support `?page=`, `?page_size=` (max 100), `?search=` and `?ordering=`. Errors come back as JSON such as `{"email": ["An employee with this email already exists."]}`.

## 10. Security notes
* No secrets in code: `settings.py` reads everything from environment variables and refuses to start if the secret key or DB password is missing. `.env` is in `.gitignore`; only `.env.example` is committed.
* Passwords are hashed by Django and validated against Django's password rules; the login error never says whether the username or password was wrong.
* Every endpoint requires a token except login. Role checks and "own rows only" scoping run on the server.
* Logout deletes the token; changing a password issues a new one; deactivating an employee blocks login.
* CORS only allows the origins listed in `CORS_ALLOWED_ORIGINS`.
* **Before real production use**, also add: HTTPS, token expiry or JWT with refresh, login rate-limiting, `DJANGO_DEBUG=False`, audit logging, and database backups. The token is kept in `localStorage` for simplicity, which is fine for a portfolio project but is weaker than httpOnly cookies.

## 11. Known limitations / ideas to extend
* Deleting an employee permanently deletes their records (use status *Inactive* to keep history).
* Drop-downs load up to 100 employees; very large companies would need a searchable picker.
* No leave-balance quotas, overtime, tax slabs or bulk attendance upload yet.
* Payslip uses "Rs." because the built-in PDF fonts lack the ₹ glyph.

## 12. Pushing to GitHub
```bash
git init && git add . && git status     # confirm .env is NOT listed
git commit -m "Employee management and payroll system"
git remote add origin https://github.com/<you>/<repo>.git && git push -u origin main
```
