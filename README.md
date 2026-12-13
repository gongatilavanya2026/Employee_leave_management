# Employee Leave Management System - LeaveDesk

A full-stack web application that helps employees apply for leave and allows administrators to manage leave requests. LeaveDesk allows employees to submit and track leave requests while administrators review, approve or reject them.

The application consists of two independently runnable Flask applications: a REST API backend and a separate browser-facing Client application. The Client communicates with the backend through REST API endpoints using AJAX requests.

## 1. Features

### Employee
- Register and log in using name/email and password.
- View a personal leave dashboard.
- Apply for leave by entering the leave type, dates and reason.
- View leave-request status and admin comments.
- Edit or cancel requests while they are Pending.
- View personal leave-request history.

### Admin
- View leave requests from all employees.
- Filter requests by status.
- View employee details along with leave information.
- Approve or reject pending requests.
- Add comments to leave decisions.
- View employee leave-request history.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | Flask, Flask REST API |
| Database | SQLite |
| ORM | SQLAlchemy |
| Frontend | HTML, CSS, Bootstrap |
| Client-side scripting | JavaScript, jQuery |
| API Authentication | JWT |
| Password Security | Werkzeug |
| Session Management | Flask-Session |
| Caching | Flask-Caching |
| Logging | Python Logging |
| Testing | Pytest |

## 3. Project Structure

```
Employee_leave_management/
│
├── api_app/
│   ├── app/
│   │   ├── routes/
│   │   ├── models.py
│   │   ├── config.py
│   │   └── __init__.py
│   ├── tests/
│   ├── requirements.txt
│   └── run.py
│
├── client_app/
│   ├── app/
│   │   ├── templates/
│   │   ├── static/
│   │   ├── routes.py
│   │   └── __init__.py
│   ├── tests/
│   ├── requirements.txt
│   └── run.py
│
├── Screenshots/
├── .gitignore
└── README.md
```

The project contains two separate Flask applications:

- **API Application:** Handles database operations, authentication, authorization, business logic and leave-request management.
- **Client Application:** Handles the user interface, login pages, dashboards and AJAX communication with the API.

## 4. Application Workflow

The application follows a client-server architecture.

1. The employee or administrator opens the Client application.
2. The user logs in using their registered credentials.
3. The Client sends the login request to the Flask REST API.
4. The API validates the credentials and generates an access token.
5. The Client stores the token and user information in its server-side session.
6. The user accesses features according to their assigned role.
7. The Client sends AJAX requests to the API for leave-related operations.
8. The API validates the request, checks permissions and interacts with the database.
9. The Client displays the updated information without requiring a full-page reload.

## 5. Setup and Run

### Prerequisites

- Python 3.10 or later.
- Visual Studio Code or any Python-supported IDE.
- Git (optional).
- A modern web browser.

### 5.1 Start the API

Open the first terminal from the project root:

```powershell
cd api_app

python -m venv venv

.\venv\Scripts\Activate.ps1

pip install -r requirements.txt

Copy-Item .env.example .env

$env:FLASK_APP = "run.py"

flask init-db

flask seed

python run.py
```

The API runs at:

`http://127.0.0.1:5000`

### 5.2 Start the Client

Open a second terminal from the project root:

```powershell
cd client_app

python -m venv venv

.\venv\Scripts\Activate.ps1

pip install -r requirements.txt

Copy-Item .env.example .env

python run.py
```

The Client runs at:

`http://127.0.0.1:5001`

Open the following URL in your browser:

`http://127.0.0.1:5001`

Keep both terminals running while using the application.

## 6. Database Design

The application uses two main tables.

### Employee

Stores employee account information.

| Field | Description |
|---|---|
| id | Primary key |
| full_name | Employee's full name |
| email | Unique email address |
| password_hash | Hashed password |
| role | Admin or Employee |
| is_active | Account status |
| created_at | Account creation timestamp |

### LeaveRequest

Stores employee leave information.

| Field | Description |
|---|---|
| id | Primary key |
| employee_id | Foreign key referencing Employee |
| leave_type | Type of leave |
| start_date | Leave starting date |
| end_date | Leave ending date |
| reason | Reason for leave |
| status | Pending, Approved or Rejected |
| admin_comment | Administrator's comment |
| created_at | Request creation timestamp |

### Relationship

One Employee can have multiple LeaveRequest records, while each LeaveRequest belongs to exactly one Employee.

```text
Employee
   |
   | 1
   |
   |-------------------|
                       |
                       | Many
                       |
                 LeaveRequest
```

The relationship is implemented using SQLAlchemy ORM with primary keys, foreign keys and appropriate constraints.

## 7. REST API Endpoints

The backend exposes REST API endpoints for authentication and leave management.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Log in and receive an access token |
| POST | `/api/auth/register` | Register an employee |
| GET | `/api/auth/me` | Get the logged-in user |
| GET | `/api/leaves` | List leave requests |
| POST | `/api/leaves` | Create a leave request |
| GET | `/api/leaves/<id>` | Get a leave request |
| PUT/PATCH | `/api/leaves/<id>` | Update a pending request |
| DELETE | `/api/leaves/<id>` | Cancel a pending request |
| PATCH | `/api/leaves/<id>/decision` | Approve or reject a request |

### HTTP Response Codes

| Status Code | Description |
|---|---|
| 200 | Successful request |
| 201 | Resource created successfully |
| 400 | Invalid request or validation error |
| 401 | Authentication required or invalid token |
| 403 | Access forbidden |
| 404 | Requested resource not found |
| 500 | Internal server error |

## 8. Business Rules and Validations

The following rules are enforced by the backend:

- Employees can view, edit and cancel only their own leave requests.
- Employees cannot approve or reject leave requests.
- Employees cannot modify the status or administrator comment through employee APIs.
- Administrators can view all employee leave requests.
- Only Pending requests can be approved or rejected.
- Only Pending requests can be edited or cancelled by their owners.
- The end date must not be earlier than the start date.
- Required fields must be provided when creating a request.
- Invalid input and unauthorized operations are rejected by the API.

## 9. Security and Authentication

- Passwords are stored as hashes using Werkzeug security utilities.
- JWT authentication is used to protect API endpoints.
- The Client stores the API token in a server-side Flask session.
- Role-based authorization is enforced by the backend.
- Employees cannot access another employee's leave records.
- Expired or invalid tokens result in authentication errors.
- CSRF protection is used for state-changing Client requests.
- Secret keys are configured through environment variables rather than committed to source control.

## 10. Caching and Logging

### Caching
- Flask-Caching is used for selected read operations.
- Frequently accessed leave-request data is cached.
- A short cache expiration time (TTL) is configured.
- Cache entries are invalidated after creating, updating, cancelling, approving or rejecting requests.
- Cache keys are scoped to prevent employees from accessing another employee's cached information.

### Logging
Python logging is configured in both applications.

The logs capture:
- Successful and unsuccessful login attempts.
- Authorization failures.
- Leave-request creation and updates.
- Leave cancellations.
- Administrator approval and rejection actions.
- Unexpected application errors.

Sensitive information such as passwords, password hashes, access tokens and secret keys is not included in logs.

## 11. Run Automated Tests

Pytest is used to test both Flask applications independently.

### Run API Tests

Open a terminal:

```powershell
cd api_app

.\venv\Scripts\Activate.ps1

python -m pytest -v
```

### Run Client Tests

Open another terminal:

```powershell
cd client_app

.\venv\Scripts\Activate.ps1

python -m pytest -v
```

### Test Coverage

The test cases cover:

- Successful and unsuccessful login.
- Employee registration and authentication.
- Leave-request creation and retrieval.
- Invalid dates and missing fields.
- Employee ownership and access restrictions.
- Admin approval and rejection.
- Employee role restrictions.
- Client login and logout.
- Protected client routes.
- AJAX authentication and authorization.
- Cache invalidation after data changes.

The tests use Flask test clients and separate test configurations so they can run without manually starting the development servers.

## 12. Troubleshooting

**ModuleNotFoundError**

Activate the appropriate virtual environment and install the dependencies:

```powershell
pip install -r requirements.txt
```

**API connection error**

- Ensure the API application is running.
- Verify that the API URL is configured correctly in the Client `.env` file.
- Check whether port 5000 is available.

**Database or table not found**

From the API directory, run:

```powershell
$env:FLASK_APP = "run.py"
flask init-db
flask seed
```

**Login unsuccessful**

- Verify the registered email/name and password.
- Ensure the database has been initialized.
- Check that the employee account is active.

**Pytest import errors**

Run tests using:

```powershell
python -m pytest -v
```

Ensure the correct virtual environment is activated.

## 13. Notes

- Run the API before starting the Client.
- Keep the API and Client running in separate terminals.
- Configure the secret keys in each `.env` file before running the applications.
- Do not commit `.env` files, virtual environments, database files containing personal data, or log files.
- The Flask development servers and SQLite configuration are intended for local development and demonstration.
- The project uses a modular structure to keep the API and Client applications separate and maintainable.

---

**Project:** Employee Leave Management System - LeaveDesk  
**Backend:** Flask REST API  
**Frontend:** Flask Client Application  
**Database:** SQLite  
**Testing Framework:** Pytest