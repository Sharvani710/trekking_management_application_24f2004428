# 🏔️ Trekking Management Application

A Flask-based web application for managing trekking activities with Admin, Staff, and Trekker roles.

## Tech Stack
- **Backend:** Flask (Python)
- **Database:** SQLite with SQLAlchemy ORM
- **Authentication:** Flask-Login
- **Frontend:** Jinja2 templates + HTML5 + Bootstrap 5 (CDN)
- **Styling:** Vanilla CSS (no Tailwind CSS)

---

## Features

### 1. Admin Features
- **Dashboard:** Overview of metrics (total treks, users, staff, bookings) and recent bookings.
- **Trek Management:** Create, update, delete, approve pending treks, and assign staff to treks.
- **Staff Management:** View profiles, approve or reject staff registrations, and blacklist/unblacklist staff.
- **User/Trekker Management:** View registered users and blacklist/unblacklist trekkers.
- **Bookings Log:** Monitor and filter bookings by trek and booking status.

### 2. Staff Features
- **Dashboard:** Overview of assigned treks and participant booking counts.
- **My Treks:** View and update assigned treks (update available slots, modify status to Open, Closed, or Completed).
- **Participants Roster:** View detailed contact and booking information for trekkers registered for their treks.

### 3. Trekker/User Features
- **Dashboard:** View active bookings and featured treks.
- **Browse Treks:** Search and filter treks by location, difficulty level, and keywords.
- **Booking Management:** Book open treks (automatic slot decrement) and cancel bookings (automatic slot increment).
- **Profile Management:** Update personal profile details (email, phone, address) and change account password.

---

## Folder Structure
```
trekking_app/
├── app.py
├── config.py
├── models.py
├── init_db.py
├── requirements.txt
├── static/
│   └── css/
│       └── style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── pending_approval.html
    ├── 404.html
    ├── 403.html
    ├── auth/
    │   ├── login.html
    │   └── register.html
    ├── admin/
    │   ├── dashboard.html
    │   ├── treks.html
    │   ├── add_trek.html
    │   ├── edit_trek.html
    │   ├── assign_staff.html
    │   ├── users.html
    │   ├── staff.html
    │   └── bookings.html
    ├── staff/
    │   ├── dashboard.html
    │   ├── my_treks.html
    │   └── participants.html
    └── user/
        ├── dashboard.html
        ├── browse_treks.html
        ├── my_bookings.html
        └── profile.html
```

---

## ER Diagram (Schema Representation)
```
[User] (1) <--- (0..*) [Booking] (0..*) ---> (1) [Trek]
  | (1)                                             ^
  v (0..1)                                          | (0..*)
[StaffProfile]                                      | (assigned_staff_id)
  |                                                 |
  +-------------------------------------------------+
```

---

## Installation & Setup

1. **Clone/Navigate to the Repository:**
   ```bash
   cd trekking_management_application_24f2004428
   ```

2. **Create and Activate Virtual Environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r trekking_app/requirements.txt
   ```

4. **Initialize and Seed Database:**
   ```bash
   python trekking_app/init_db.py
   ```

5. **Run the Application:**
   ```bash
   python trekking_app/app.py
   ```

---

## Test Credentials

- **Admin Role:**
  - Username: `admin`
  - Password: `admin123`
- **Staff Role:**
  - Username: `staff1`
  - Password: `staff123`
- **Trekker 1:**
  - Username: `john`
  - Password: `john123`
- **Trekker 2:**
  - Username: `sara`
  - Password: `sara123`
