# SkillSwap — Full-stack student skill-exchange platform

SkillSwap helps students exchange knowledge: a student lists skills they can teach and skills they want to learn, discovers compatible peers, requests a swap, chats after acceptance, completes the exchange, and leaves a review.

## Technology
- **Frontend:** HTML5, CSS3, JavaScript (single-page interface)
- **Backend:** Python + Flask REST API
- **Database:** SQLite (created automatically on first run)
- **Authentication:** Flask server-side sessions
- **Password security:** Werkzeug password hashing

## Run on Windows (recommended)
1. Install Python 3.10 or later and make sure `py` works in Command Prompt.
2. Extract the ZIP file.
3. Open the `skillswap` folder in VS Code.
4. Double-click `run_windows.bat`, or run these commands in its terminal:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python app.py
   ```

   If PowerShell blocks activation, use Command Prompt and run `.venv\Scripts\activate.bat`, or run `\.venv\Scripts\python.exe -m pip install -r requirements.txt` followed by `\.venv\Scripts\python.exe app.py`.

5. Open **[https://skill-swap-pv39.onrender.com]** in your browser.

The database file `skillswap.db` is generated automatically in the project folder. The schema is also documented in `docs/database-schema.sql`.

## Demo account
- Email: `aditi@demo.com`
- Password: `demo123`

Other demo students: `rahul@demo.com`, `meera@demo.com`, `karan@demo.com` (same demo password). Demo accounts are inserted only when the database is first created and has no users.

## Features
1. Student registration and login.
2. Password hashing (Werkzeug).
3. Personal dashboard with active swaps, completed swaps, pending requests and rating.
4. Add and remove teaching skills.
5. Add and remove learning skills.
6. Career/job-role suggestions based on skills.
7. Popular skills list.
8. Search students by name or skill.
9. Compatibility score and mutual-match indicator.
10. Student profile with skills, bio, availability and reviews.
11. Send skill-swap requests with a message.
12. Accept, reject or cancel requests.
13. Mark accepted swaps as completed.
14. Chat between participants after a swap is accepted (messages refresh every three seconds).
15. Rate the other participant after completion (one review per participant per swap).
16. Average rating and review count on profiles.
17. Light/dark theme preference saved in browser local storage.
18. Responsive layout for desktop and mobile.

## Database tables
- `users` — account and student profile data.
- `skills` — teaching and learning skills; linked to users.
- `swaps` — exchange requests and workflow status.
- `messages` — chat messages linked to a swap and sender.
- `reviews` — post-completion ratings and comments.

Foreign keys, uniqueness rules, check constraints and indexes are defined in the schema. SQLite is configured to enforce foreign keys for each connection.

## API overview
- `POST /api/register`, `POST /api/login`, `POST /api/logout`
- `GET /api/me`, `PUT /api/me`
- `POST /api/skills`, `DELETE /api/skills/<id>`
- `GET /api/users`, `GET /api/users/<id>`, `GET /api/popular`
- `POST /api/swaps`, `GET /api/swaps`, `POST /api/swaps/<id>/<action>`
- `GET/POST /api/swaps/<id>/messages`
- `POST /api/swaps/<id>/review`

## Important notes
- This is a local academic demonstration, not a deployed production service.
- The application generates and stores a random local session secret in `.secret_key` on first run. Keep that file private and do not commit it. You can instead set `SKILLSWAP_SECRET_KEY` in the environment.
- For a real public deployment, use HTTPS, set a strong persistent secret, enable secure cookies, add CSRF protection and rate limiting, validate email ownership, add moderation/reporting, and use a production WSGI server.
- Chat is polling-based (3-second refresh), not WebSocket-based real-time chat.
