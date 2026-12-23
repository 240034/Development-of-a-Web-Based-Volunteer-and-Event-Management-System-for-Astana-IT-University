# evma backend

Open the repository root in VS Code. In PowerShell use the backend directory.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.setup_local
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

On first setup start local PostgreSQL on port 5432. The setup script prompts for the local postgres password and creates evma_local, evma_sprint, and a private backend/.env. Let the script generate .env automatically. Keep it outside Git. Run setup again when numbered SQL migrations are added. Keep the original migration filenames. Tests create and remove a temporary volunteer in the local development database.

For subsequent starts run only the last command from backend. Visit http://127.0.0.1:8000/docs or /health. Select backend/.venv/Scripts/python.exe in VS Code.

## Frontend integration

Use http://127.0.0.1:8000/docs for request schemas. Live Server on localhost or 127.0.0.1 port 5500 is allowed. Send JSON.
1. POST /api/auth/register with {"email":"demo@astanait.edu.kz","password":"a-unique-demo-password"}. Public signups are volunteers. Edit UNIVERSITY_DOMAIN in .env for the actual campus domain. Domain checks do not verify mailbox ownership.
2. POST /api/auth/login with the same fields. Keep access_token in memory and send Authorization: Bearer TOKEN. In Swagger Authorize paste only the token. Sign in again after 30 minutes.
3. GET /api/auth/me for navigation. GET /api/organizer/me and /api/admin/me demonstrate role guards. Only a trusted operator should grant elevated roles in PostgreSQL.
4. GET /api/skills and /api/interests for options.
5. GET or PATCH /api/volunteers/me. Omitted fields stay unchanged. Each submitted list replaces that list. Send [] to clear. Use campus local time, Monday 1 through Sunday 7. Adjacent slots are allowed. Each of first name, last name, skills, interests and availability counts for 20 percent.

Example PATCH body

    {"first_name":"Nazym","last_name":"Test","bio":"Student","experience":"One event","skill_ids":[1,2],"interest_ids":[1],"availability":[{"day":1,"start_time":"09:00","end_time":"12:00"}]}

