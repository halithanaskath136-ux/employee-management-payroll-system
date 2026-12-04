# Employee Management & Payroll System

A full-stack web application designed to simplify employee administration and payroll operations. Administrators can manage employees, departments, attendance, leave requests, salary structures, payroll processing and performance reviews through a centralized dashboard.

## Project Overview

The Employee Management & Payroll System provides an organized platform for managing essential HR activities. It includes role-based access for administrators and employees, allowing users to access features according to their roles.

## Key Features

- **Dashboard:** Overview of employee and HR-related information.
- **Employee Management:** Add, view, update and manage employee records.
- **Department Management:** Organize employees by department.
- **Attendance Management:** Maintain daily attendance records and check-in/check-out functionality.
- **Leave Management:** Submit, review, approve and reject leave requests.
- **Salary Structure:** Manage employee salary components and deductions.
- **Payroll Management:** Calculate and process employee payroll.
- **Payslip Generation:** Generate downloadable PDF payslips.
- **Performance Management:** Maintain employee performance reviews.
- **Reports & Analytics:** View HR-related reports and dashboard statistics.
- **Role-Based Access:** Separate administrator and employee permissions.

## Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python, JavaScript |
| Backend | Django, Django REST Framework |
| Frontend | React 18, Vite |
| Database | PostgreSQL |
| UI | HTML, CSS |
| Data Visualization | Recharts |
| PDF Generation | ReportLab |
| API Testing | Postman |
| Version Control | Git, GitHub |

## System Architecture

The application follows a full-stack architecture:

1. React frontend provides the user interface.
2. Django REST Framework handles backend operations and API requests.
3. PostgreSQL stores application data.
4. Token-based authentication manages user access.

## Project Structure

```text
employee-management-payroll-system/
│
├── backend/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── employees/
│   │   ├── attendance/
│   │   ├── leaves/
│   │   ├── payroll/
│   │   ├── performance/
│   │   ├── reports/
│   │   └── common/
│   │
│   ├── config/
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   └── styles.css
│   ├── package.json
│   └── .env.example
│
├── docs/
│   └── postman_collection.json
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/halithanaskath136-ux/employee-management-payroll-system.git
cd employee-management-payroll-system
```

### 2. Configure the Database

Open PostgreSQL and create a database and user:

```sql
CREATE USER hr_user WITH PASSWORD 'your-password';
CREATE DATABASE hr_payroll OWNER hr_user;
```

### 3. Backend Setup

Open PowerShell:

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1

pip install -r requirements.txt

copy .env.example .env
```

Update the `.env` file with your local database credentials and Django secret key.

Run migrations:

```powershell
python manage.py migrate
```

Create an administrator account:

```powershell
python manage.py createsuperuser
```

Start the backend server:

```powershell
python manage.py runserver
```

Backend URL: http://127.0.0.1:8000/

### 4. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend URL: http://localhost:5173/

Open the frontend URL in your browser and log in using your administrator account.

## Database Modules

The application includes the following major database entities:

- User
- Department
- Employee
- Attendance
- Leave Request
- Salary Structure
- Payroll
- Performance Review

PostgreSQL is used for structured data storage and relationship management.

## Security Features

- Token-based authentication.
- Role-based access control.
- Password hashing through Django.
- Environment variables for sensitive configuration.
- Employee-specific data access restrictions.
- `.gitignore` configuration to exclude local environment files.

**Note:** This is a portfolio project. Additional production security measures, including HTTPS, token expiry, rate limiting and audit logging, would be required before real-world deployment.

## Testing

The main application modules were manually checked during local execution:

- Login and Dashboard
- Employee and Department Management
- Attendance Management
- Leave Management
- Payroll and Salary Structure
- Performance Management
- Reports and Analytics
- Data persistence after page refresh

## Future Enhancements

- Advanced HR analytics.
- Automated email notifications.
- Employee self-service improvements.
- Enhanced reporting and export options.
- Additional security and deployment features.

## 📸 Project Screenshots

### Dashboard
![Dashboard](docs/screenshots/Screenshot%202026-12-04%20125731.png)

### Employee Management
![Employee Management](docs/screenshots/Screenshot%202026-12-04%20125749.png)

### Attendance
![Attendance](docs/screenshots/Screenshot%202026-12-04%20125811.png)

### Payroll
![Payroll](docs/screenshots/Screenshot%202026-12-04%20125829.png)

### Reports
![Reports](docs/screenshots/Screenshot%202026-12-04%20125847.png)

## Developer

**V. Halitha Naskath**

B.Sc. Computer Science Student

**GitHub:**  
https://github.com/halithanaskath136-ux

---
