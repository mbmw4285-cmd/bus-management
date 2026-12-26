# CampusRide — College Bus Management System

A responsive Flask web application for college bus operations. Includes student/admin/driver roles, SQLite database, nearest-stop calculation, route/stop management, student bus assignments, announcements and browser-based live GPS sharing.

## Requirements
- Python 3.10+
- Internet connection for Leaflet map tiles and CDN assets
- A modern browser; GPS requires HTTPS in production (localhost is allowed for development)

## Run locally
1. Extract the ZIP.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended):
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install packages: `pip install -r requirements.txt`
5. Start: `python app.py`
6. Open `http://127.0.0.1:5000`

The SQLite database `bus_management.db` is automatically created and seeded on first run.

## Demo accounts
- Admin: `admin@college.edu` / `Admin@123`
- Student: `student@college.edu` / `Student@123`

Students can register from the login page. Driver accounts can be created by an administrator directly in the `users` table with role `driver`, or added through a future user-management screen.

## Main workflows
- **Admin:** create buses, routes and stops; assign students to a route and stop; publish announcements.
- **Student:** view assigned transport, request browser location permission, find the five nearest stops and view live bus locations.
- **Driver:** sign in with a driver account, select a bus and start GPS sharing. The browser sends coordinates to the server while the page remains active.
- **Live map:** student bus list refreshes every 10 seconds. GPS is updated whenever the driver browser receives a new location.

## Database
Tables: `users`, `buses`, `routes`, `stops`, `assignments`, `notifications`. Foreign keys are enabled. Database file: `bus_management.db`.

## Important production notes
This is a college-project starter, not a production-hardened transport platform. Before real deployment:
- Set a strong random `SECRET_KEY` environment variable.
- Use HTTPS; browser geolocation is restricted to secure contexts.
- Add CSRF protection, rate limiting, password reset, email verification and audit logs.
- Restrict driver-to-bus assignment and add admin-managed driver accounts.
- Use PostgreSQL for multi-instance/cloud deployment and configure backups.
- Add consent, retention and access policies for student and driver location data.
- Do not rely on browser GPS if the driver closes the page; use a dedicated GPS device/driver app for continuous tracking.
- Configure the correct college stop coordinates, routes, bus schedules and actual student assignments.

## Project structure
```
college_bus_management_system/
  app.py
  requirements.txt
  README.md
  templates/
    base.html login.html register.html student.html admin.html driver.html
  static/
    app.js
    style.css
```
