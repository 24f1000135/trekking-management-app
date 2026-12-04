# Trekking Management App

A role-based web application and REST API built with **Python, Flask, SQLAlchemy, and Docker** that replaces manual spreadsheet tracking with automated trek approvals, staff assignment, slot-controlled bookings, and trek history management.

---

## Features

### Role-Based Access Control
- **Admin**
  - View system-wide statistics (trekkers, staff, treks, bookings) and trekking history.
  - Create, edit, approve, and soft-delete treks.
  - Approve, reject, or remove staff registrations and assign approved staff to treks.
  - Search and blacklist/unblacklist user accounts.
- **Trek Staff**
  - View assigned treks, participant counts, and open treks.
  - Update trek status (`Open`, `Closed`, `Completed`) and manage available slots.
  - View registered trekkers and cancel or restore bookings.
- **Trekker**
  - Search and filter open treks by name, difficulty, and location.
  - Book treks with automatic slot decrementing and duplicate-booking prevention.
  - View booking details, complete payment, cancel bookings (restoring slots), and track trekking history.

### REST API
- Token-authenticated JSON API (`/api/*`) using signed, expiring Bearer tokens (`itsdangerous`, 24-hour expiry).
- Role-enforced endpoints for trek CRUD, trekker bookings, payments, cancellations, and health monitoring (`/api/health`).

---

## Tech Stack

- **Backend:** Python 3.12, Flask, Flask-SQLAlchemy
- **Database:** SQLite
- **Frontend:** Jinja2, HTML5, CSS3, Bootstrap 4
- **Security & Auth:** `werkzeug.security` (password hashing), `itsdangerous` (signed API tokens), session-based web auth
- **Containerisation:** Docker

---

## Database Schema

```mermaid
erDiagram
    USERS ||--o| STAFF_PROFILES : has
    USERS ||--o{ TREKS : manages
    USERS ||--o{ BOOKINGS : makes
    TREKS ||--o{ BOOKINGS : receives

    USERS {
        int id PK
        string name
        string email UK
        string password
        string contact
        string role
        boolean is_blacklisted
    }
    STAFF_PROFILES {
        int id PK
        string staff_status
        int experience
        string specialization
        int user_id FK
    }
    TREKS {
        int id PK
        string title
        string location
        string difficulty
        int duration
        int total_slots
        int available_slots
        string status
        datetime start_date
        datetime end_date
        boolean is_removed
        int staff_id FK
    }
    BOOKINGS {
        int id PK
        datetime booking_date
        string status
        string payment_status
        int trek_id FK
        int user_id FK
    }
```

---

## Project Structure

```text
trekking-management-app/
├── app.py              # Application entry point, DB initialization, Admin seeding
├── models.py           # SQLAlchemy models (User, StaffProfile, Trek, Booking)
├── auth.py             # Authentication routes (login, register, staff_register, logout)
├── admin.py            # Admin blueprint (treks, staff approvals, user management)
├── staff.py            # Staff blueprint (trek status, slots, participant management)
├── trekker.py          # Trekker blueprint (search, bookings, payments, cancellations)
├── api.py              # Token-authenticated REST API & /api/health
├── templates/          # Jinja2 HTML templates grouped by role
├── static/             # CSS and static assets
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container build configuration
└── .dockerignore
```

---

## Getting Started

### Run Locally

1. **Clone the repository**
   ```bash
   git clone https://github.com/24f1000135/trekking-management-app.git
   cd trekking-management-app
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies and run**
   ```bash
   pip install -r requirements.txt
   python app.py
   ```

4. Open **http://127.0.0.1:5000** in your browser. The SQLite database and default Admin account are created automatically on first run.

### Run with Docker

```bash
docker build -t trekking-management-app .
docker run -p 5000:5000 trekking-management-app
```

---

## Default Admin Credentials

- **Email:** `admin@mail.com`
- **Password:** `admin123`

---

## REST API Endpoints

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Service health check (`{"status": "ok"}`) |
| `POST` | `/api/register` | Public | Register a new Trekker account |
| `POST` | `/api/login` | Public | Authenticate and receive a Bearer token |
| `GET` | `/api/treks` | Bearer Token | List treks (supports `search`, `difficulty`, `location`) |
| `GET` | `/api/treks/<id>` | Bearer Token | Get details for a specific trek |
| `POST` | `/api/treks` | Admin Token | Create a new trek |
| `PUT` | `/api/treks/<id>` | Admin Token | Update trek details or slots |
| `DELETE` | `/api/treks/<id>` | Admin Token | Soft-delete a trek |
| `GET` | `/api/bookings` | Trekker Token | List authenticated Trekker's bookings |
| `POST` | `/api/bookings` | Trekker Token | Book an open trek |
| `POST` | `/api/bookings/<id>/pay` | Trekker Token | Mark a booking as paid |
| `POST` | `/api/bookings/<id>/cancel` | Trekker Token | Cancel a booking and restore slot |

### Example `curl` Requests (PowerShell)

```powershell
# Health check
curl.exe -s http://127.0.0.1:5000/api/health

# Login to get Bearer token
curl.exe -s -X POST http://127.0.0.1:5000/api/login -H "Content-Type: application/json" -d '{\"email\":\"admin@mail.com\",\"password\":\"admin123\"}'

# List treks
curl.exe -s http://127.0.0.1:5000/api/treks -H "Authorization: Bearer <YOUR_TOKEN>"
```

---

## Screenshots

> Add your screenshots to a `screenshots/` folder in the repository and update the filenames below:

- **Admin Dashboard:** ![Admin Dashboard](screenshots/admin-dashboard.png)
- **Staff Dashboard:** ![Staff Dashboard](screenshots/staff-dashboard.png)
- **Trekker Dashboard:** ![Trekker Dashboard](screenshots/trekker-dashboard.png)
- **Docker Container:** ![Docker Container](screenshots/docker.png)