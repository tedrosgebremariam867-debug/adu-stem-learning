# ADU.EDU.ET Learning Platform

A functional Flask + SQLite learning library for Ethiopian Grades 9–12.

## Included features
- Free student registration and login
- Admin, teacher and student roles
- Admin role management for promoting teachers
- Shared database for all learning resources
- Upload textbooks, notes and video lessons
- Organize by grade, subject, resource type and unit
- Search and filter the learning library
- Stream uploaded videos and view PDFs in-browser
- Teacher can delete their own resources; admins can manage all resources
- Responsive desktop/mobile layout

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run:
   ```bash
   python -m venv .venv
   ```
4. Activate the environment:
   - Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
5. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
6. Start:
   ```bash
   python app.py
   ```
7. Open http://127.0.0.1:5000

## First admin login
- Email: `admin@adu.edu.et`
- Password: `ChangeMe123!`

Immediately change this password and set a unique `ADU_SECRET_KEY` before any public deployment. Promote trusted teacher accounts through Admin → Users.

## Important production checklist
This is a working starter application, not a hosted production deployment. Before opening it to the public:
- Use HTTPS and a strong secret key from environment variables.
- Replace the starter admin password.
- Use a production WSGI server (for example, Waitress on Windows or Gunicorn on Linux).
- Configure database and uploaded-file backups.
- Add malware scanning and stricter upload quotas/content moderation.
- Consider object storage for large videos and a CDN for reliable playback.
- Add CSRF protection, rate limiting, password reset, email verification and audit logging.
- Confirm rights/permissions for every textbook, note and video uploaded. Upload original or authorized materials only.

The first version focuses on a dependable shared learning-resource library. Quiz authoring, student progress, certificates, live classes and payment features can be added as separate modules.
